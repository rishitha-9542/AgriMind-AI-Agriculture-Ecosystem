-- Run this once as MySQL root to create AgriMind databases and local app user.
CREATE DATABASE IF NOT EXISTS agrimind_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE DATABASE IF NOT EXISTS agrimind_test_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- Optional dedicated application user (update password before use in production):
-- CREATE USER IF NOT EXISTS 'agrimind_user'@'127.0.0.1' IDENTIFIED BY 'change_me_local_password';
-- GRANT ALL PRIVILEGES ON agrimind_db.* TO 'agrimind_user'@'127.0.0.1';
-- GRANT ALL PRIVILEGES ON agrimind_test_db.* TO 'agrimind_user'@'127.0.0.1';
-- FLUSH PRIVILEGES;
