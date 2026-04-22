-- Seed data for users and user_settings tables

-- Insert 20 users (ignore if already exist)
INSERT IGNORE INTO users (name, email, password_hash, role) VALUES
('User 1', 'user1@user1', 'scrypt:32768:8:1$BFvbr62kRQL5QoeK$662d805b905343f4ff81a1c7145669d336796713bb44660b83d1aa59977115ce3cd178cfecfec054218daf03493aaf9ca61d1fa0405d9bb44a90ce7c8fa56d43', 'user'),
('User 2', 'user2@user2', 'scrypt:32768:8:1$ZGGNihydo2JhljrP$7d424b02e3aa0f9a7dcfe00358c28b873c4552085ccfd823f64838a25140ee6813fb7f1b9e9cc15f8ae2254533464aa921b198c897ddce3b5ffb87959dae37e6', 'user'),
('User 3', 'user3@user3', 'scrypt:32768:8:1$Clcvu3Hs635ZlnTo$92e5fd527c02e0696b364fd4426d87254c7a5f5743b09440c5ea0c191000811a7eb8595cb55b2c1c8f77889f7b4f4d4c585bc3f95518ef54464ab7254d2a875d', 'user'),
('User 4', 'user4@user4', 'scrypt:32768:8:1$YuUhEhP6q2KLv94L$4c2ab6dd3cf7493829f6233ac87fb17afdaebb53af356da9b97a8ac9933d4997168bbd2b7053d01656c5850168ba79eb287d5507b64444e42a66a045d4061509', 'user'),
('User 5', 'user5@user5', 'scrypt:32768:8:1$xyLGrHWx3zNb2JBZ$ae977b7c1e0017035e1b2ab53b9ee6694ecb2bfadffa19ab369c9a63a59fc156b0d75631b528bebd7397c1786d7364ee314b30a99cc7bbd185848c9382c0d153', 'user'),
('User 6', 'user6@user6', 'scrypt:32768:8:1$dTw7atsGiUSXs3GW$9851c2fc3741172d4173d358aee748c546ac8d319dfe13e574f67e0b1b4d69eb5290d17598c7030f2e0313033f8ff5027dc917472ecf26fcaacab0147a6a2305', 'user'),
('User 7', 'user7@user7', 'scrypt:32768:8:1$pluqduGdNZwkyX4p$dbb821ca9d4aeb73feef2134731a67d8462514e0b8735b162913dc35a5ceffc5353b3cd425ec70883a413f4b8414599ec242a8a29156bb5ccd9685afe4f9b26f', 'user'),
('User 8', 'user8@user8', 'scrypt:32768:8:1$cemlC6twkP7mwvHN$b58d2289f1d408bfc8e7620ef9f1d4165db43619ff406274bd39cbca535e4d1d2c03a1b1a5988a6a77234f1f0dfeaee7acf979f165bd9cc9ba94eab34140dc5e', 'user'),
('User 9', 'user9@user9', 'scrypt:32768:8:1$aHBC1F47j5PozuUI$095db7380b4b955c7e4214600cb30cdb78d081afd75c07f9634a9adc894d03b10f9a331101ff12f474addd60046f1d0252e46b8cc08ea6b2328162419c8a8c96', 'user'),
('User 10', 'user10@user10', 'scrypt:32768:8:1$UBjfujCF6ON4tbbi$b0396389cedca3d49edaf72867cb9b05d962ee6acf859d684985c06c05d3b40dfe4830696c677cae7f8c8c557245c04992461db808fe7a15b815dc460703a4c0', 'user'),
('User 11', 'user11@user11', 'scrypt:32768:8:1$UuvYbduJjYXNsljr$e8fe0e369db92514fb8a22dc4936c389c307ab2c844dc604360b85f0a516d7602f3afdf89d865ea64176f324b630f8509436247ddb20aad78aa1c062f9e38625', 'user'),
('User 12', 'user12@user12', 'scrypt:32768:8:1$0CTGYTuZTTfGxpCh$17d9a5829676478b3491c2d71d3047953c618eb339f5fb15c1adfadd359d04b2e036baffaa53e9a527a0b9a98a0db29579c502cf108f9d416a32bef9c62e2d7d', 'user'),
('User 13', 'user13@user13', 'scrypt:32768:8:1$B5yj3N9TVSSkVHnV$347af1b2cf329d118d5985a29d6f69cf767bf1f03507dbb62cab23970fa26301dfd72e1e2c5c8a515e25512308efaa492dd91096d98ce402a6dc26b4b23c970a', 'user'),
('User 14', 'user14@user14', 'scrypt:32768:8:1$0C9XhhG0BUXDe4Ss$c4f33864e3ea6dfc973540b4fb091a173bb477aee25a368b22e72a3f5b45f2bb199cb662f4ee90f1933e97f261d3a04fc0c7e2282fcd8be66b7eb1bcc1ed6b31', 'user'),
('User 15', 'user15@user15', 'scrypt:32768:8:1$r2mWl6A6hl5r9V44$ae048ca63316e6a3d5f41ff850a1c4a7e331b359079c2a26837cc92d8c4e4bb1955f6c23bfa4845d632704767e4b2f10c95169b14175acd16e8e28f3cb0a19c7', 'user'),
('User 16', 'user16@user16', 'scrypt:32768:8:1$NXwP7EU8kK92DiES$a7e78aed3afa7d8e4f7ee55015a9f208ebb94171904ff26b80593d8c4b97dc9275db4d0c2c400c3da53713fd228092f7e2d2d1bd8fdebe8caf32c1fb306a97f5', 'user'),
('User 17', 'user17@user17', 'scrypt:32768:8:1$tv7pk8nmIacs87iO$0746982257be29900c79c0d9aefe9f166a8efbe5c6c2d63100a203b05d4c86ad8d50b3246139897d4e6d6eaec81ea87af0149210e9ca22170d53a297d943a93b', 'user'),
('User 18', 'user18@user18', 'scrypt:32768:8:1$sNV2Kb4CnbE5A5p3$6c3d215363fd0d8105e62fcd3503b83ba2dceb834b045de3de4bd787e773e07ea948f4a84f38396e216a9b61dc2f5f89c6d4cf7ae4736fdf38f18377bca68a6e', 'user'),
('User 19', 'user19@user19', 'scrypt:32768:8:1$twwUS8gE2biNWLuR$09254e2300a6f8730222c8a2d9c55007cb1b13bd4578a24802405ebd0b77fa6489d5e63ae14eb071cea411d66b302cd7c115e55757fd02f32127695fa62adaf8', 'user'),
('User 20', 'user20@user20', 'scrypt:32768:8:1$OYiqlVonZrhH2vpq$2b810f1f5e9a2c8d6c2762b7af10f72310cf291053cedb8a0c8cd0195362e1a1ec2e5fb4bb0bfce909f696aaa349518d5f64d9140e09ca7ea86213dbc814dd38', 'user');

-- Insert user_settings for each user (ignore if already exist)
INSERT IGNORE INTO user_settings (user_id, preferred_units, plant_type_profile, watering_sensitivity, email_alerts, sms_alerts) VALUES
(1, 'imperial', 'Tomatoes', 'medium', TRUE, FALSE),
(2, 'metric', 'Lettuce', 'low', TRUE, TRUE),
(3, 'imperial', 'Carrots', 'high', FALSE, FALSE),
(4, 'metric', 'Peppers', 'medium', TRUE, FALSE),
(5, 'imperial', 'Spinach', 'low', TRUE, TRUE),
(6, 'metric', 'Cucumbers', 'high', FALSE, FALSE),
(7, 'imperial', 'Basil', 'medium', TRUE, FALSE),
(8, 'metric', 'Strawberries', 'low', TRUE, TRUE),
(9, 'imperial', 'Zucchini', 'high', FALSE, FALSE),
(10, 'metric', 'Kale', 'medium', TRUE, FALSE),
(11, 'imperial', 'Radishes', 'low', TRUE, TRUE),
(12, 'metric', 'Eggplant', 'high', FALSE, FALSE),
(13, 'imperial', 'Broccoli', 'medium', TRUE, FALSE),
(14, 'metric', 'Onions', 'low', TRUE, TRUE),
(15, 'imperial', 'Garlic', 'high', FALSE, FALSE),
(16, 'metric', 'Herbs', 'medium', TRUE, FALSE),
(17, 'imperial', 'Beans', 'low', TRUE, TRUE),
(18, 'metric', 'Corn', 'high', FALSE, FALSE),
(19, 'imperial', 'Potatoes', 'medium', TRUE, FALSE),
(20, 'metric', 'Squash', 'low', TRUE, TRUE);