create database if not exists shopease
Character set utf8mb4;

create table if not exists users(
	id int auto_increment Primary key,
    name varchar(50) Not null,
    email varchar(254) not null unique,
    password_hash varchar(255) not null,
    is_verified boolean not null default false,
    created_at timestamp not null default current_timestamp
);


