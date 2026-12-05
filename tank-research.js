// Country research trees and vehicle presentation data for Steel Arena.
window.TANK_RESEARCH = {
  costs: [0, 110, 230, 390],
  // Per-vehicle silhouette tuning: hull width/height/length, bow rise/taper,
  // turret width/height/length, turret-face rise/taper, gun length/caliber.
  designs: {
    'ussr-light-1': { hull:{width:.92,height:.90,length:1.12,frontRise:.04,frontTaper:.20}, turret:{width:.81,height:.83,length:.79,frontRise:.05,frontTaper:.20}, gun:{length:.86,caliber:.88} },
    'ussr-light-2': { hull:{width:.98,height:.95,length:1.04,frontRise:.10,frontTaper:.25}, turret:{width:.90,height:.92,length:.93,frontRise:.08,frontTaper:.28}, gun:{length:.97,caliber:.86} },
    'ussr-light-3': { hull:{width:1.02,height:.93,length:1.14,frontRise:.02,frontTaper:.14}, turret:{width:.86,height:.90,length:.83,frontRise:.04,frontTaper:.18}, gun:{length:1.08,caliber:.92} },
    'ussr-light-4': { hull:{width:1.04,height:1.02,length:1.17,frontRise:.12,frontTaper:.22}, turret:{width:.99,height:.95,length:1.01,frontRise:.12,frontTaper:.24}, gun:{length:1.19,caliber:.94} },
    'ussr-medium-1': { hull:{width:1.05,height:.99,length:1.03,frontRise:.14,frontTaper:.22}, turret:{width:.95,height:.98,length:1.08,frontRise:.12,frontTaper:.24}, gun:{length:1.02,caliber:1.02} },
    'ussr-medium-2': { hull:{width:1.02,height:1.04,length:1.07,frontRise:.15,frontTaper:.25}, turret:{width:1.06,height:1.01,length:1.16,frontRise:.14,frontTaper:.27}, gun:{length:1.18,caliber:.94} },
    'ussr-medium-3': { hull:{width:.99,height:.96,length:1.15,frontRise:.12,frontTaper:.17}, turret:{width:1.01,height:.97,length:1.05,frontRise:.10,frontTaper:.19}, gun:{length:1.10,caliber:1.00} },
    'ussr-medium-4': { hull:{width:1.10,height:1.08,length:1.09,frontRise:.18,frontTaper:.29}, turret:{width:1.09,height:1.04,length:1.08,frontRise:.15,frontTaper:.31}, gun:{length:1.17,caliber:1.10} },
    'ussr-heavy-1': { hull:{width:1.13,height:1.10,length:.95,frontRise:.03,frontTaper:.11}, turret:{width:1.07,height:1.10,length:.97,frontRise:.04,frontTaper:.10}, gun:{length:.90,caliber:1.14} },
    'ussr-heavy-2': { hull:{width:1.06,height:1.03,length:1.10,frontRise:.14,frontTaper:.23}, turret:{width:1.03,height:1.00,length:1.13,frontRise:.13,frontTaper:.28}, gun:{length:1.22,caliber:1.20} },
    'ussr-heavy-3': { hull:{width:1.01,height:1.05,length:1.14,frontRise:.20,frontTaper:.31}, turret:{width:1.15,height:1.04,length:1.07,frontRise:.22,frontTaper:.32}, gun:{length:1.16,caliber:1.15} },
    'ussr-heavy-4': { hull:{width:1.05,height:.97,length:1.18,frontRise:.13,frontTaper:.26}, turret:{width:1.08,height:.98,length:1.11,frontRise:.18,frontTaper:.29}, gun:{length:1.18,caliber:1.04} },
    'germany-light-1': { hull:{width:.90,height:.94,length:1.05,frontRise:.02,frontTaper:.08}, turret:{width:.78,height:.88,length:.86,frontRise:.03,frontTaper:.12}, gun:{length:.92,caliber:.84} },
    'germany-light-2': { hull:{width:.95,height:.91,length:1.16,frontRise:.08,frontTaper:.18}, turret:{width:.89,height:.90,length:1.00,frontRise:.10,frontTaper:.21}, gun:{length:1.08,caliber:.90} },
    'germany-light-3': { hull:{width:.98,height:.98,length:1.08,frontRise:.05,frontTaper:.12}, turret:{width:.94,height:1.00,length:1.04,frontRise:.07,frontTaper:.17}, gun:{length:1.20,caliber:.86} },
    'germany-light-4': { hull:{width:1.03,height:.92,length:1.20,frontRise:.11,frontTaper:.23}, turret:{width:.96,height:.93,length:1.12,frontRise:.12,frontTaper:.25}, gun:{length:1.24,caliber:.91} },
    'germany-medium-1': { hull:{width:1.08,height:1.07,length:.98,frontRise:.01,frontTaper:.06}, turret:{width:.91,height:1.02,length:.98,frontRise:.02,frontTaper:.08}, gun:{length:1.04,caliber:1.04} },
    'germany-medium-2': { hull:{width:1.03,height:1.02,length:1.10,frontRise:.16,frontTaper:.28}, turret:{width:1.02,height:1.02,length:1.14,frontRise:.17,frontTaper:.30}, gun:{length:1.20,caliber:1.07} },
    'germany-medium-3': { hull:{width:1.12,height:1.09,length:1.06,frontRise:.09,frontTaper:.19}, turret:{width:1.08,height:1.11,length:1.08,frontRise:.12,frontTaper:.24}, gun:{length:1.17,caliber:1.12} },
    'germany-medium-4': { hull:{width:.98,height:.91,length:1.18,frontRise:.19,frontTaper:.32}, turret:{width:.96,height:.91,length:1.11,frontRise:.20,frontTaper:.34}, gun:{length:1.25,caliber:.88} },
    'germany-heavy-1': { hull:{width:1.09,height:1.12,length:1.01,frontRise:.02,frontTaper:.05}, turret:{width:1.02,height:1.13,length:.99,frontRise:.03,frontTaper:.07}, gun:{length:1.10,caliber:1.08} },
    'germany-heavy-2': { hull:{width:1.14,height:1.07,length:1.12,frontRise:.10,frontTaper:.20}, turret:{width:1.10,height:1.08,length:1.16,frontRise:.11,frontTaper:.23}, gun:{length:1.22,caliber:1.14} },
    'germany-heavy-3': { hull:{width:1.17,height:1.13,length:1.08,frontRise:.04,frontTaper:.10}, turret:{width:1.18,height:1.15,length:1.04,frontRise:.06,frontTaper:.13}, gun:{length:1.18,caliber:1.18} },
    'germany-heavy-4': { hull:{width:1.20,height:1.15,length:1.14,frontRise:.01,frontTaper:.04}, turret:{width:1.19,height:1.17,length:1.10,frontRise:.02,frontTaper:.06}, gun:{length:1.12,caliber:1.20} },
    'usa-light-1': { hull:{width:.96,height:1.02,length:1.00,frontRise:.01,frontTaper:.04}, turret:{width:.85,height:.94,length:.88,frontRise:.02,frontTaper:.08}, gun:{length:.89,caliber:.86} },
    'usa-light-2': { hull:{width:.93,height:.96,length:1.14,frontRise:.04,frontTaper:.11}, turret:{width:.88,height:.92,length:.95,frontRise:.05,frontTaper:.14}, gun:{length:.98,caliber:.90} },
    'usa-light-3': { hull:{width:1.00,height:1.04,length:1.10,frontRise:.07,frontTaper:.17}, turret:{width:.94,height:1.02,length:1.02,frontRise:.08,frontTaper:.20}, gun:{length:1.14,caliber:.88} },
    'usa-light-4': { hull:{width:1.05,height:.98,length:1.19,frontRise:.13,frontTaper:.24}, turret:{width:.98,height:.96,length:1.14,frontRise:.14,frontTaper:.28}, gun:{length:1.23,caliber:.91} },
    'usa-medium-1': { hull:{width:1.12,height:1.04,length:1.01,frontRise:.04,frontTaper:.12}, turret:{width:1.04,height:1.06,length:.95,frontRise:.06,frontTaper:.14}, gun:{length:.96,caliber:.98} },
    'usa-medium-2': { hull:{width:1.10,height:1.12,length:1.07,frontRise:.15,frontTaper:.27}, turret:{width:1.13,height:1.14,length:1.08,frontRise:.17,frontTaper:.29}, gun:{length:1.14,caliber:1.04} },
    'usa-medium-3': { hull:{width:1.03,height:1.03,length:1.12,frontRise:.11,frontTaper:.20}, turret:{width:1.07,height:1.08,length:1.13,frontRise:.13,frontTaper:.24}, gun:{length:1.16,caliber:1.03} },
    'usa-medium-4': { hull:{width:1.14,height:1.08,length:1.10,frontRise:.17,frontTaper:.30}, turret:{width:1.16,height:1.12,length:1.10,frontRise:.19,frontTaper:.32}, gun:{length:1.21,caliber:1.12} },
    'usa-heavy-1': { hull:{width:1.16,height:1.13,length:.97,frontRise:.03,frontTaper:.09}, turret:{width:1.10,height:1.14,length:.93,frontRise:.05,frontTaper:.11}, gun:{length:.94,caliber:1.16} },
    'usa-heavy-2': { hull:{width:1.10,height:1.08,length:1.09,frontRise:.16,frontTaper:.26}, turret:{width:1.13,height:1.16,length:1.12,frontRise:.18,frontTaper:.29}, gun:{length:1.22,caliber:1.18} },
    'usa-heavy-3': { hull:{width:1.14,height:1.11,length:1.16,frontRise:.10,frontTaper:.18}, turret:{width:1.18,height:1.12,length:1.13,frontRise:.12,frontTaper:.22}, gun:{length:1.17,caliber:1.20} },
    'usa-heavy-4': { hull:{width:1.08,height:1.02,length:1.18,frontRise:.19,frontTaper:.31}, turret:{width:1.12,height:1.05,length:1.17,frontRise:.21,frontTaper:.33}, gun:{length:1.24,caliber:1.16} }
  },
  countries: [
    {
      id: 'ussr', name: 'СССР', flag: '🟥', color: '#91ad58',
      doctrine: 'Манёвренность: быстрый разгон и поворот корпуса, но немного слабее броня.',
      bonuses: { hp: 1, speed: 1.09, turn: 1.12, armor: .96, reload: .98, damage: 1.02, penetration: 1, turret: 1 },
      branches: [
        { id: 'light', name: 'Лёгкие танки', base: 'scout', vehicles: [
          ['БТ-7', 'scout', 'Высокая скорость, тонкая броня.'],
          ['Т-50', 'scout', 'Быстрый разведчик с улучшенной живучестью.'],
          ['ЛТТБ', 'scout', 'Манёвренный танк для фланговых атак.'],
          ['Т-54 облегчённый', 'sniper', 'Подвижная машина с точным орудием.']
        ]},
        { id: 'medium', name: 'Средние танки', base: 'medium', vehicles: [
          ['Т-34', 'medium', 'Универсальная машина для первого боя.'],
          ['Т-34-85', 'medium', 'Усиленное орудие и надёжная броня.'],
          ['Т-44', 'medium', 'Быстрый средний танк с крепким корпусом.'],
          ['Т-54', 'medium', 'Сильная броня и уверенная огневая мощь.']
        ]},
        { id: 'heavy', name: 'Тяжёлые танки', base: 'heavy', vehicles: [
          ['КВ-1', 'heavy', 'Крепкая броня помогает держать передовую.'],
          ['ИС-2', 'heavy', 'Мощный выстрел и медленный темп боя.'],
          ['ИС-3', 'heavy', 'Защищённая машина для прорыва обороны.'],
          ['Т-10', 'heavy', 'Быстрый для своего класса тяжёлый танк.']
        ]}
      ]
    },
    {
      id: 'germany', name: 'Германия', flag: '🇩🇪', color: '#929987',
      doctrine: 'Точность: высокое пробитие и точное орудие, перезарядка медленнее.',
      bonuses: { hp: .99, speed: .99, turn: .94, armor: 1.04, reload: 1.08, damage: 1.05, penetration: 1.13, turret: 1.08 },
      branches: [
        { id: 'light', name: 'Лёгкие танки', base: 'scout', vehicles: [
          ['Panzer II', 'scout', 'Лёгкий танк для разведки и быстрых атак.'],
          ['VK 16.02 Leopard', 'scout', 'Быстрый разведчик с улучшенной пушкой.'],
          ['Spähpanzer SP I C', 'sniper', 'Лёгкая машина с точным орудием.'],
          ['Ru 251', 'sniper', 'Скоростной танк для дальних флангов.']
        ]},
        { id: 'medium', name: 'Средние танки', base: 'medium', vehicles: [
          ['Panzer IV', 'medium', 'Сбалансированное орудие и удобная перезарядка.'],
          ['Panther', 'sniper', 'Сильное пробитие для точной стрельбы.'],
          ['E 50', 'medium', 'Крепкий корпус и мощное орудие.'],
          ['Leopard 1', 'sniper', 'Точный и быстрый танк с лёгкой бронёй.']
        ]},
        { id: 'heavy', name: 'Тяжёлые танки', base: 'heavy', vehicles: [
          ['Tiger I', 'heavy', 'Тяжёлый танк с мощной пушкой.'],
          ['Tiger II', 'heavy', 'Усиленная броня и высокое пробитие.'],
          ['E 75', 'heavy', 'Медленный штурмовик для передовой.'],
          ['Maus', 'heavy', 'Очень крепкий танк с неторопливым темпом.']
        ]}
      ]
    },
    {
      id: 'usa', name: 'США', flag: '🇺🇸', color: '#718da2',
      doctrine: 'Надёжность: крепкая броня и быстрая перезарядка, без ярко выраженных слабостей.',
      bonuses: { hp: 1.08, speed: 1, turn: 1.02, armor: 1.06, reload: .91, damage: 1, penetration: 1, turret: 1.04 },
      branches: [
        { id: 'light', name: 'Лёгкие танки', base: 'scout', vehicles: [
          ['M3 Stuart', 'scout', 'Быстрый разведчик с быстрой перезарядкой.'],
          ['M24 Chaffee', 'scout', 'Манёвренный танк для обхода противника.'],
          ['T37', 'sniper', 'Лёгкая машина с улучшенным орудием.'],
          ['T92', 'sniper', 'Быстрый разведчик для дальнего боя.']
        ]},
        { id: 'medium', name: 'Средние танки', base: 'medium', vehicles: [
          ['M4 Sherman', 'medium', 'Надёжная стартовая машина с быстрой перезарядкой.'],
          ['M26 Pershing', 'medium', 'Сочетает хорошую броню и сильное орудие.'],
          ['M46 Patton', 'sniper', 'Точная пушка и гибкая тактика.'],
          ['M48 Patton', 'medium', 'Крепкий универсальный танк для любого боя.']
        ]},
        { id: 'heavy', name: 'Тяжёлые танки', base: 'heavy', vehicles: [
          ['M6', 'heavy', 'Тяжёлый танк с надёжным корпусом.'],
          ['T29', 'heavy', 'Крепкая башня и мощный выстрел.'],
          ['T32', 'heavy', 'Усиленная броня для затяжных боёв.'],
          ['T110E5', 'heavy', 'Быстрый тяжёлый танк с универсальной защитой.']
        ]}
      ]
    }
  ]
};
