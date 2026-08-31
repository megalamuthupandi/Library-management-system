CREATE DATABASE `librarydb`;
USE `librarydb`;
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(100) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL
);
desc users;

SELECT * FROM books;
CREATE TABLE `librarydb`.`books` ( 
    `id` INT(11) NOT NULL AUTO_INCREMENT , 
    `title` VARCHAR(255) NOT NULL , 
    `author` VARCHAR(255) NOT NULL , 
    `average_rating` FLOAT NULL , 
    `isbn` VARCHAR(10) NOT NULL , 
    `isbn13` VARCHAR(13) NOT NULL , 
    `language_code` VARCHAR(3) NOT NULL , 
    `num_pages` INT(5) NOT NULL , 
    `ratings_count` INT(11) NOT NULL , 
    `text_reviews_count` INT(11) NOT NULL , 
    `publication_date` DATE NOT NULL , 
    `publisher` VARCHAR(255) NOT NULL , 
    `total_quantity` INT(11) NOT NULL , 
    `available_quantity` INT(11) NOT NULL , 
    `rented_count` INT(11) NOT NULL , 
    PRIMARY KEY (`id`)) ENGINE = InnoDB;
    
ALTER TABLE books
ADD COLUMN category VARCHAR(100) NOT NULL AFTER author;

CREATE TABLE `librarydb`.`members` ( 
    `id` INT(11) NOT NULL AUTO_INCREMENT , 
    `name` VARCHAR(100) NOT NULL , 
    `email` VARCHAR(100) NOT NULL ,
    `registered_on` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP , 
    `outstanding_debt` FLOAT NOT NULL , 
    `amount_spent` FLOAT NOT NULL , 
    PRIMARY KEY (`id`)) ENGINE = InnoDB;

ALTER TABLE members
MODIFY outstanding_debt DECIMAL(10,2) NOT NULL DEFAULT 0.00;

ALTER TABLE members
MODIFY amount_spent FLOAT NOT NULL DEFAULT 0;

DESCRIBE members;

CREATE TABLE `librarydb`.`transactions` ( 
    `id` INT(11) NOT NULL AUTO_INCREMENT , 
    `book_id` INT(11) NOT NULL , 
    `member_id` INT(11) NOT NULL , 
    `per_day_fee` FLOAT NOT NULL , 
    `borrowed_on` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP , 
    `returned_on` TIMESTAMP NULL , 
    `total_charge` FLOAT NULL , 
    `amount_paid` FLOAT NULL , 
    PRIMARY KEY (`id`),
    FOREIGN KEY (`book_id`) REFERENCES books(`id`),
    FOREIGN KEY (`member_id`) REFERENCES members(`id`)) ENGINE = InnoDB;
    
    SELECT * FROM transactions;
    
    SELECT id, title, total_quantity, available_quantity, rented_count
FROM books
WHERE id = 2002;

SELECT * FROM books;