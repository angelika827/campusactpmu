CREATE DATABASE IF NOT EXISTS campusact CHARACTER SET utf8mb4;
USE campusact;

CREATE TABLE users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  login_id VARCHAR(30) NOT NULL UNIQUE,          -- matric no. / staff ID
  full_name VARCHAR(100) NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  role ENUM('student','committee','advisor','admin') NOT NULL,
  is_active TINYINT(1) NOT NULL DEFAULT 1        -- soft-delete: never erase history
) ENGINE=InnoDB;

CREATE TABLE students (
  user_id INT PRIMARY KEY,
  programme_name VARCHAR(50) NOT NULL DEFAULT 'DIT',
  class_name VARCHAR(20),
  advisor_id INT NULL,
  FOREIGN KEY (user_id) REFERENCES users(id),
  FOREIGN KEY (advisor_id) REFERENCES users(id)
) ENGINE=InnoDB;

CREATE TABLE programmes (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(150) NOT NULL,
  category ENUM('Academic','Sports','Cultural') NOT NULL,
  session_year VARCHAR(9) NOT NULL,              -- e.g. 2026/2027
  semester TINYINT NOT NULL,
  event_date DATE NOT NULL,
  venue VARCHAR(100),
  status ENUM('draft','verified') NOT NULL DEFAULT 'draft',
  qr_token VARCHAR(64) NOT NULL UNIQUE,
  created_by INT NOT NULL,
  FOREIGN KEY (created_by) REFERENCES users(id)
) ENGINE=InnoDB;

CREATE TABLE committee_members (
  id INT AUTO_INCREMENT PRIMARY KEY,
  programme_id INT NOT NULL,
  student_id INT NOT NULL,
  role_name VARCHAR(50) NOT NULL,
  unit VARCHAR(50),
  FOREIGN KEY (programme_id) REFERENCES programmes(id),
  FOREIGN KEY (student_id) REFERENCES users(id)
) ENGINE=InnoDB;

CREATE TABLE attendance (
  id INT AUTO_INCREMENT PRIMARY KEY,
  programme_id INT NOT NULL,
  student_id INT NOT NULL,
  scanned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  status ENUM('draft','verified') NOT NULL DEFAULT 'draft',
  UNIQUE KEY one_scan (programme_id, student_id),
  FOREIGN KEY (programme_id) REFERENCES programmes(id),
  FOREIGN KEY (student_id) REFERENCES users(id)
) ENGINE=InnoDB;

CREATE TABLE award_nominations (
  id INT AUTO_INCREMENT PRIMARY KEY,
  student_id INT NOT NULL UNIQUE,
  nominated_by INT NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (student_id) REFERENCES users(id),
  FOREIGN KEY (nominated_by) REFERENCES users(id)
) ENGINE=InnoDB;
