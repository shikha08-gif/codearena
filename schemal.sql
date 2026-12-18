CREATE DATABASE IF NOT EXISTS codearena;

USE codearena;

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('student', 'admin') NOT NULL DEFAULT 'student',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS problems (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    slug VARCHAR(220) NOT NULL UNIQUE,
    category VARCHAR(50) NOT NULL,
    difficulty ENUM('Easy', 'Medium', 'Hard') NOT NULL,
    statement TEXT NOT NULL,
    input_format TEXT,
    output_format TEXT,
    constraints_text TEXT,
    points INT NOT NULL DEFAULT 10,
    time_limit_ms INT NOT NULL DEFAULT 2000,
    memory_limit_mb INT NOT NULL DEFAULT 128,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS submissions (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    problem_id INT NOT NULL,
    language VARCHAR(40) NOT NULL,
    source_code MEDIUMTEXT NOT NULL,
    status VARCHAR(40) NOT NULL DEFAULT 'Pending',
    score INT NOT NULL DEFAULT 0,
    execution_time_ms INT NULL,
    memory_kb INT NULL,
    submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    KEY idx_submissions_user_date (user_id, submitted_at),
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (problem_id) REFERENCES problems(id)
);

CREATE TABLE IF NOT EXISTS test_cases (
    id INT AUTO_INCREMENT PRIMARY KEY,
    problem_id INT NOT NULL,
    input_data MEDIUMTEXT NOT NULL,
    expected_output MEDIUMTEXT NOT NULL,
    is_sample BOOLEAN NOT NULL DEFAULT FALSE,
    KEY idx_test_cases_problem (problem_id),
    FOREIGN KEY (problem_id) REFERENCES problems(id)
);

CREATE TABLE IF NOT EXISTS password_resets (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    token_hash CHAR(64) NOT NULL UNIQUE,
    expires_at DATETIME NOT NULL,
    used_at DATETIME NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    KEY idx_password_resets_user_expiry (user_id, expires_at),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS bookmarks (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    problem_id INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_bookmark (user_id, problem_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (problem_id) REFERENCES problems(id) ON DELETE CASCADE
);

INSERT INTO problems
    (title, slug, category, difficulty, statement,
     input_format, output_format, constraints_text, points)
SELECT
    'Hello World', 'hello-world', 'Python', 'Easy',
    'Write a program to print Hello World.',
    'No input required.',
    'Print Hello World.',
    'Use a valid Python print statement.', 10
WHERE NOT EXISTS (
    SELECT 1 FROM problems WHERE slug = 'hello-world'
);

INSERT INTO problems
    (title, slug, category, difficulty, statement,
     input_format, output_format, constraints_text, points)
SELECT
    'Add Two Numbers', 'add-two-numbers', 'Python', 'Easy',
    'Read two integers and print their sum.',
    'Two integers a and b.',
    'Print a + b.',
    'Integers are within the normal 32-bit range.', 10
WHERE NOT EXISTS (
    SELECT 1 FROM problems WHERE slug = 'add-two-numbers'
);

INSERT INTO problems
    (title, slug, category, difficulty, statement,
     input_format, output_format, constraints_text, points)
SELECT
    'Even or Odd', 'even-or-odd', 'C', 'Easy',
    'Determine whether an integer is even or odd.',
    'One integer n.',
    'Print Even or Odd.',
    'Use the remainder operator.', 10
WHERE NOT EXISTS (
    SELECT 1 FROM problems WHERE slug = 'even-or-odd'
);

INSERT INTO problems
    (title, slug, category, difficulty, statement,
     input_format, output_format, constraints_text, points)
SELECT
    'Largest of Three', 'largest-of-three', 'C++', 'Easy',
    'Find the largest of three integers.',
    'Three integers a, b and c.',
    'Print the largest integer.',
    'The integers may be equal.', 10
WHERE NOT EXISTS (
    SELECT 1 FROM problems WHERE slug = 'largest-of-three'
);

INSERT INTO problems
    (title, slug, category, difficulty, statement,
     input_format, output_format, constraints_text, points)
SELECT
    'Factorial', 'factorial', 'Python', 'Easy',
    'Calculate the factorial of a non-negative integer.',
    'One integer n.',
    'Print n factorial.',
    '0 <= n <= 12.', 10
WHERE NOT EXISTS (
    SELECT 1 FROM problems WHERE slug = 'factorial'
);

INSERT INTO problems
    (title, slug, category, difficulty, statement,
     input_format, output_format, constraints_text, points)
SELECT
    'Prime Number', 'prime-number', 'Java', 'Easy',
    'Check whether a number is prime.',
    'One integer n.',
    'Print Prime or Not Prime.',
    'n >= 2 for prime numbers.', 10
WHERE NOT EXISTS (
    SELECT 1 FROM problems WHERE slug = 'prime-number'
);

INSERT INTO problems
    (title, slug, category, difficulty, statement,
     input_format, output_format, constraints_text, points)
SELECT
    'Reverse a String', 'reverse-a-string', 'Python', 'Easy',
    'Print a string in reverse order.',
    'One string.',
    'Print the reversed string.',
    'The string may contain letters and digits.', 10
WHERE NOT EXISTS (
    SELECT 1 FROM problems WHERE slug = 'reverse-a-string'
);

INSERT INTO problems
    (title, slug, category, difficulty, statement,
     input_format, output_format, constraints_text, points)
SELECT
    'Sum of Array', 'sum-of-array', 'C', 'Easy',
    'Calculate the sum of all elements in an array.',
    'An integer n followed by n integers.',
    'Print the array sum.',
    '1 <= n <= 100.', 10
WHERE NOT EXISTS (
    SELECT 1 FROM problems WHERE slug = 'sum-of-array'
);

INSERT INTO problems
    (title, slug, category, difficulty, statement,
     input_format, output_format, constraints_text, points)
SELECT
    'Binary Search', 'binary-search', 'DSA', 'Medium',
    'Find a target value in a sorted array using binary search.',
    'A sorted array and a target value.',
    'Print the target index, or -1 if absent.',
    'Use binary search.', 20
WHERE NOT EXISTS (
    SELECT 1 FROM problems WHERE slug = 'binary-search'
);

INSERT INTO problems
    (title, slug, category, difficulty, statement,
     input_format, output_format, constraints_text, points)
SELECT
    'Fibonacci Number', 'fibonacci-number', 'Java', 'Medium',
    'Print the nth Fibonacci number.',
    'One integer n.',
    'Print the nth Fibonacci number.',
    '0 <= n <= 40.', 20
WHERE NOT EXISTS (
    SELECT 1 FROM problems WHERE slug = 'fibonacci-number'
);

UPDATE problems
SET statement = 'Determine whether an integer is even or odd.',
    input_format = 'One integer n.',
    output_format = 'Print Even if n is divisible by 2; otherwise print Odd.'
WHERE slug = 'even-or-odd';

UPDATE problems
SET input_format = 'Three integers a, b, and c on one line, separated by spaces.',
    output_format = 'Print the largest integer.'
WHERE slug = 'largest-of-three';

UPDATE problems
SET output_format = 'Print Prime if n is prime; otherwise print Not Prime.'
WHERE slug = 'prime-number';

UPDATE problems
SET input_format = 'First print n, then print n space-separated integers on the next line.',
    output_format = 'Print the sum of the array elements.'
WHERE slug = 'sum-of-array';

UPDATE problems
SET input_format = 'First print n, then print n sorted space-separated integers, then print the target value.',
    output_format = 'Print the zero-based index of the target, or -1 if it is absent.'
WHERE slug = 'binary-search';

UPDATE problems
SET statement = 'Print the nth Fibonacci number, where F(0) = 0 and F(1) = 1.'
WHERE slug = 'fibonacci-number';

INSERT INTO test_cases
    (problem_id, input_data, expected_output, is_sample)
SELECT id, '', 'Hello World', TRUE
FROM problems
WHERE slug = 'hello-world'
  AND NOT EXISTS (
      SELECT 1 FROM test_cases
      WHERE problem_id = problems.id AND input_data = ''
  );

INSERT INTO test_cases
    (problem_id, input_data, expected_output, is_sample)
SELECT id, '2 3', '5', TRUE
FROM problems
WHERE slug = 'add-two-numbers'
  AND NOT EXISTS (
      SELECT 1 FROM test_cases
      WHERE problem_id = problems.id
        AND input_data = '2 3'
  );

INSERT INTO test_cases
    (problem_id, input_data, expected_output, is_sample)
SELECT id, '10 20', '30', FALSE
FROM problems
WHERE slug = 'add-two-numbers'
  AND NOT EXISTS (
      SELECT 1 FROM test_cases
      WHERE problem_id = problems.id
        AND input_data = '10 20'
  );

INSERT INTO test_cases
    (problem_id, input_data, expected_output, is_sample)
SELECT id, '-4 9', '5', FALSE
FROM problems
WHERE slug = 'add-two-numbers'
  AND NOT EXISTS (
      SELECT 1 FROM test_cases
      WHERE problem_id = problems.id
        AND input_data = '-4 9'
  );

INSERT INTO test_cases
    (problem_id, input_data, expected_output, is_sample)
SELECT id, '4', 'Even', TRUE
FROM problems
WHERE slug = 'even-or-odd'
  AND NOT EXISTS (
      SELECT 1 FROM test_cases
      WHERE problem_id = problems.id AND input_data = '4'
  );

INSERT INTO test_cases
    (problem_id, input_data, expected_output, is_sample)
SELECT id, '3', 'Odd', FALSE
FROM problems
WHERE slug = 'even-or-odd'
  AND NOT EXISTS (
      SELECT 1 FROM test_cases
      WHERE problem_id = problems.id AND input_data = '3'
  );

INSERT INTO test_cases
    (problem_id, input_data, expected_output, is_sample)
SELECT id, '1 9 -2', '9', TRUE
FROM problems
WHERE slug = 'largest-of-three'
  AND NOT EXISTS (
      SELECT 1 FROM test_cases
      WHERE problem_id = problems.id AND input_data = '1 9 -2'
  );

INSERT INTO test_cases
    (problem_id, input_data, expected_output, is_sample)
SELECT id, '5', '120', TRUE
FROM problems
WHERE slug = 'factorial'
  AND NOT EXISTS (
      SELECT 1 FROM test_cases
      WHERE problem_id = problems.id AND input_data = '5'
  );

INSERT INTO test_cases
    (problem_id, input_data, expected_output, is_sample)
SELECT id, '7', 'Prime', TRUE
FROM problems
WHERE slug = 'prime-number'
  AND NOT EXISTS (
      SELECT 1 FROM test_cases
      WHERE problem_id = problems.id AND input_data = '7'
  );

INSERT INTO test_cases
    (problem_id, input_data, expected_output, is_sample)
SELECT id, '1', 'Not Prime', FALSE
FROM problems
WHERE slug = 'prime-number'
  AND NOT EXISTS (
      SELECT 1 FROM test_cases
      WHERE problem_id = problems.id AND input_data = '1'
  );

INSERT INTO test_cases
    (problem_id, input_data, expected_output, is_sample)
SELECT id, 'arena', 'anera', TRUE
FROM problems
WHERE slug = 'reverse-a-string'
  AND NOT EXISTS (
      SELECT 1 FROM test_cases
      WHERE problem_id = problems.id AND input_data = 'arena'
  );

INSERT INTO test_cases
    (problem_id, input_data, expected_output, is_sample)
SELECT id, '4
1 2 3 4', '10', TRUE
FROM problems
WHERE slug = 'sum-of-array'
  AND NOT EXISTS (
      SELECT 1 FROM test_cases
      WHERE problem_id = problems.id AND input_data = '4
1 2 3 4'
  );

INSERT INTO test_cases
    (problem_id, input_data, expected_output, is_sample)
SELECT id, '6
1 3 5 7 9 11
7', '3', TRUE
FROM problems
WHERE slug = 'binary-search'
  AND NOT EXISTS (
      SELECT 1 FROM test_cases
      WHERE problem_id = problems.id AND input_data = '6
1 3 5 7 9 11
7'
  );

INSERT INTO test_cases
    (problem_id, input_data, expected_output, is_sample)
SELECT id, '7', '13', TRUE
FROM problems
WHERE slug = 'fibonacci-number'
  AND NOT EXISTS (
      SELECT 1 FROM test_cases
      WHERE problem_id = problems.id AND input_data = '7'
  );
