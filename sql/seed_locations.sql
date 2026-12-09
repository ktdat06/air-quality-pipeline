INSERT INTO locations (location_id, name, latitude, longitude) VALUES
    ('HN',  'Hà Nội',          21.03,   105.85),
    ('DN',  'Đà Nẵng',         16.05,   108.20),
    ('HCM', 'TP. Hồ Chí Minh', 10.78,   106.70),
    ('CT',  'Cần Thơ',         10.05,   105.75)
ON CONFLICT (location_id) DO NOTHING;