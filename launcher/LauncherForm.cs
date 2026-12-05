using System.Diagnostics;
using System.Drawing;
using System.Net.Http.Headers;
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Serialization;
using System.Windows.Forms;

namespace TankArenaLauncher;

internal sealed class LauncherForm : Form
{
    private const string ApiBase = "https://api.github.com/repos/kastokoss/TankGame/contents";
    private static readonly HttpClient Http = CreateHttpClient();

    private readonly string gameRoot = AppContext.BaseDirectory;
    private readonly string gameExe;
    private readonly Label statusLabel;
    private readonly ProgressBar progressBar;
    private readonly Button playButton;
    private readonly Button checkButton;
    private string githubToken = "";
    private bool updating;
    private bool launchAfterUpdate;

    public LauncherForm()
    {
        gameExe = Path.Combine(gameRoot, "TankArenaDesktop.exe");
        Text = "Стальная арена · лаунчер";
        StartPosition = FormStartPosition.CenterScreen;
        ClientSize = new Size(480, 260);
        FormBorderStyle = FormBorderStyle.FixedDialog;
        MaximizeBox = false;
        MinimizeBox = true;
        BackColor = Color.FromArgb(15, 24, 21);
        ForeColor = Color.FromArgb(230, 238, 215);
        Font = new Font("Segoe UI", 10);

        var title = new Label
        {
            Text = "СТАЛЬНАЯ АРЕНА",
            Font = new Font("Segoe UI", 18, FontStyle.Bold),
            ForeColor = Color.FromArgb(224, 185, 87),
            Location = new Point(26, 22),
            Size = new Size(420, 38)
        };
        Controls.Add(title);

        var subtitle = new Label
        {
            Text = "Проверяю обновления игры при каждом запуске",
            ForeColor = Color.FromArgb(176, 190, 169),
            Location = new Point(29, 68),
            Size = new Size(420, 24)
        };
        Controls.Add(subtitle);

        statusLabel = new Label
        {
            Text = "Подключаюсь к GitHub…",
            Location = new Point(29, 112),
            Size = new Size(420, 28),
            AutoEllipsis = true
        };
        Controls.Add(statusLabel);

        progressBar = new ProgressBar
        {
            Location = new Point(29, 149),
            Size = new Size(420, 12),
            Style = ProgressBarStyle.Marquee
        };
        Controls.Add(progressBar);

        playButton = new Button
        {
            Text = "Играть",
            Location = new Point(29, 185),
            Size = new Size(190, 46),
            Enabled = CanPlay(),
            FlatStyle = FlatStyle.Flat,
            BackColor = Color.FromArgb(224, 185, 87),
            ForeColor = Color.FromArgb(22, 27, 21),
            Font = new Font("Segoe UI", 11, FontStyle.Bold)
        };
        playButton.Click += (_, _) => RequestLaunch();
        Controls.Add(playButton);

        checkButton = new Button
        {
            Text = "Проверить снова",
            Location = new Point(236, 185),
            Size = new Size(213, 46),
            Enabled = false,
            FlatStyle = FlatStyle.Flat,
            BackColor = Color.FromArgb(32, 48, 41),
            ForeColor = Color.FromArgb(230, 238, 215)
        };
        checkButton.Click += async (_, _) => await CheckUpdatesAsync();
        Controls.Add(checkButton);

        Shown += async (_, _) => await CheckUpdatesAsync();
    }

    private static HttpClient CreateHttpClient()
    {
        var client = new HttpClient { Timeout = TimeSpan.FromSeconds(30) };
        client.DefaultRequestHeaders.UserAgent.ParseAdd("TankArenaLauncher/1.0");
        return client;
    }

    private async Task CheckUpdatesAsync()
    {
        if (updating) return;
        updating = true;
        // Keep the installed version available while checking GitHub. If the user
        // presses Play during an update, launch it as soon as the check completes.
        playButton.Enabled = CanPlay();
        checkButton.Enabled = false;
        progressBar.Style = ProgressBarStyle.Marquee;
        statusLabel.Text = "Проверяю версию на GitHub…";

        var stageDir = Path.Combine(gameRoot, ".tankarena-update-staging");
        try
        {
            using var manifestResponse = await SendApiRequestAsync("launcher/manifest.json");
            manifestResponse.EnsureSuccessStatusCode();
            var manifestJson = await manifestResponse.Content.ReadAsStringAsync();
            var manifest = JsonSerializer.Deserialize<UpdateManifest>(manifestJson);
            if (manifest is null || string.IsNullOrWhiteSpace(manifest.Version) || manifest.Files.Count == 0)
                throw new InvalidDataException("Манифест обновлений пуст или повреждён.");

            if (Directory.Exists(stageDir)) Directory.Delete(stageDir, recursive: true);
            Directory.CreateDirectory(stageDir);

            var pending = new List<PendingFile>();
            foreach (var file in manifest.Files)
            {
                ValidateFileEntry(file);
                var destination = Path.Combine(gameRoot, file.Target);
                if (File.Exists(destination) &&
                    string.Equals(await GetSha256Async(destination), file.Sha256, StringComparison.OrdinalIgnoreCase))
                    continue;
                pending.Add(new PendingFile(file, destination));
            }

            foreach (var item in pending)
            {
                statusLabel.Text = $"Скачиваю {item.File.Target}…";
                var stagedFile = Path.Combine(stageDir, item.File.Target);
                await DownloadFileAsync(item.File.Source, stagedFile);
                if (!string.Equals(await GetSha256Async(stagedFile), item.File.Sha256, StringComparison.OrdinalIgnoreCase))
                    throw new InvalidDataException($"Проверка файла {item.File.Target} не пройдена.");
            }

            foreach (var item in pending)
                File.Move(Path.Combine(stageDir, item.File.Target), item.Destination, overwrite: true);

            statusLabel.Text = pending.Count == 0
                ? $"Игра актуальна · версия {manifest.Version}"
                : $"Обновлено · версия {manifest.Version}";
            await File.WriteAllTextAsync(Path.Combine(gameRoot, ".tankarena-version"), manifest.Version);
        }
        catch
        {
            statusLabel.Text = CanPlay()
                ? "GitHub недоступен — можно запустить установленную версию."
                : "Не удалось скачать игру. Проверьте подключение к интернету.";
        }
        finally
        {
            if (Directory.Exists(stageDir))
            {
                try { Directory.Delete(stageDir, recursive: true); }
                catch { /* A later launch will clean up the staging folder. */ }
            }
            progressBar.Style = ProgressBarStyle.Blocks;
            progressBar.Value = 100;
            playButton.Enabled = CanPlay();
            checkButton.Enabled = true;
            updating = false;
            if (!CanPlay()) statusLabel.Text = "Не хватает файлов игры. Распакуйте архив полностью или подключитесь к интернету для загрузки.";
            if (launchAfterUpdate)
            {
                launchAfterUpdate = false;
                if (CanPlay()) LaunchGame();
            }
        }
    }

    private void RequestLaunch()
    {
        if (updating)
        {
            launchAfterUpdate = true;
            playButton.Enabled = false;
            statusLabel.Text = "Запускаю игру после проверки обновлений…";
            return;
        }

        LaunchGame();
    }

    private static void ValidateFileEntry(UpdateFile file)
    {
        if (string.IsNullOrWhiteSpace(file.Source) || file.Source.StartsWith('/') || file.Source.Contains('\\') ||
            file.Source.Split('/').Any(part => part.Length == 0 || part is "." or ".."))
            throw new InvalidDataException("В манифесте указан недопустимый источник файла.");
        if (string.IsNullOrWhiteSpace(file.Target) || Path.GetFileName(file.Target) != file.Target ||
            file.Target is "." or "..")
            throw new InvalidDataException("В манифесте указан недопустимый файл установки.");
        if (file.Sha256.Length != 64 || file.Sha256.Any(ch => !Uri.IsHexDigit(ch)))
            throw new InvalidDataException($"Для {file.Target} отсутствует корректная контрольная сумма.");
    }

    private HttpRequestMessage CreateApiRequest(string source)
    {
        var encoded = string.Join('/', source.Split('/').Select(Uri.EscapeDataString));
        var uri = $"{ApiBase}/{encoded}?ref=main";
        var request = new HttpRequestMessage(HttpMethod.Get, uri);
        if (!string.IsNullOrWhiteSpace(githubToken))
            request.Headers.Authorization = new AuthenticationHeaderValue("Bearer", githubToken);
        request.Headers.Accept.ParseAdd("application/vnd.github.raw+json");
        request.Headers.Add("X-GitHub-Api-Version", "2022-11-28");
        return request;
    }

    private async Task<HttpResponseMessage> SendApiRequestAsync(
        string source,
        HttpCompletionOption completionOption = HttpCompletionOption.ResponseContentRead)
    {
        var response = await Http.SendAsync(CreateApiRequest(source), completionOption);
        if (response.IsSuccessStatusCode || !string.IsNullOrWhiteSpace(githubToken) ||
            response.StatusCode is not (System.Net.HttpStatusCode.NotFound or
                System.Net.HttpStatusCode.Unauthorized or System.Net.HttpStatusCode.Forbidden))
            return response;

        try
        {
            githubToken = await GetGitHubTokenAsync();
        }
        catch
        {
            return response;
        }

        response.Dispose();
        return await Http.SendAsync(CreateApiRequest(source), completionOption);
    }

    private static async Task<string> GetGitHubTokenAsync()
    {
        var startInfo = new ProcessStartInfo
        {
            FileName = "git",
            UseShellExecute = false,
            RedirectStandardInput = true,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            CreateNoWindow = true
        };
        startInfo.ArgumentList.Add("credential");
        startInfo.ArgumentList.Add("fill");
        startInfo.Environment["GIT_TERMINAL_PROMPT"] = "0";
        startInfo.Environment["GCM_INTERACTIVE"] = "Never";

        using var process = new Process { StartInfo = startInfo };
        process.Start();
        await process.StandardInput.WriteAsync("protocol=https\nhost=github.com\n\n");
        process.StandardInput.Close();
        var outputTask = process.StandardOutput.ReadToEndAsync();
        var errorTask = process.StandardError.ReadToEndAsync();
        await process.WaitForExitAsync();
        var output = await outputTask;
        _ = await errorTask;
        if (process.ExitCode != 0)
            throw new InvalidOperationException("Не удалось получить сохранённый вход GitHub через Git.");

        var tokenLine = output.Split(new[] { '\r', '\n' }, StringSplitOptions.RemoveEmptyEntries)
            .FirstOrDefault(line => line.StartsWith("password=", StringComparison.Ordinal));
        var token = tokenLine?[("password=".Length)..];
        if (string.IsNullOrWhiteSpace(token))
            throw new InvalidOperationException("Нет сохранённого входа GitHub для закрытого репозитория.");
        return token;
    }

    private async Task DownloadFileAsync(string source, string destination)
    {
        using var response = await SendApiRequestAsync(source, HttpCompletionOption.ResponseHeadersRead);
        response.EnsureSuccessStatusCode();
        await using var input = await response.Content.ReadAsStreamAsync();
        await using var output = File.Create(destination);
        await input.CopyToAsync(output);
    }

    private static async Task<string> GetSha256Async(string path)
    {
        await using var stream = File.OpenRead(path);
        var hash = await SHA256.HashDataAsync(stream);
        return Convert.ToHexString(hash).ToLowerInvariant();
    }

    private bool CanPlay() => File.Exists(gameExe) &&
                              File.Exists(Path.Combine(gameRoot, "tank-game.html")) &&
                              File.Exists(Path.Combine(gameRoot, "tank-camo.png"));

    private void LaunchGame()
    {
        if (!CanPlay())
        {
            statusLabel.Text = "Не найдены файлы игры. Распакуйте архив целиком.";
            playButton.Enabled = false;
            return;
        }

        try
        {
            Process.Start(new ProcessStartInfo
            {
                FileName = gameExe,
                WorkingDirectory = gameRoot,
                UseShellExecute = true
            });
            Close();
        }
        catch (Exception exception)
        {
            MessageBox.Show(this, exception.Message, "Не удалось запустить игру", MessageBoxButtons.OK, MessageBoxIcon.Error);
        }
    }

    private sealed class UpdateManifest
    {
        [JsonPropertyName("version")]
        public string Version { get; set; } = "";

        [JsonPropertyName("files")]
        public List<UpdateFile> Files { get; set; } = [];
    }

    private sealed class UpdateFile
    {
        [JsonPropertyName("source")]
        public string Source { get; set; } = "";

        [JsonPropertyName("target")]
        public string Target { get; set; } = "";

        [JsonPropertyName("sha256")]
        public string Sha256 { get; set; } = "";
    }

    private sealed record PendingFile(UpdateFile File, string Destination);
}
