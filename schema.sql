CREATE TABLE IF NOT EXISTS sales (
  id SERIAL PRIMARY KEY, region TEXT NOT NULL, product TEXT NOT NULL,
  amount NUMERIC(12,2) NOT NULL, sale_date DATE NOT NULL, sales_rep TEXT);

-- read-only role used by the agent (run as admin)
-- CREATE ROLE ops_readonly LOGIN PASSWORD 'password';
-- GRANT CONNECT ON DATABASE ops TO ops_readonly;
-- GRANT SELECT ON sales TO ops_readonly;

-- sample data
INSERT INTO sales (region, product, amount, sale_date, sales_rep) VALUES
 ('South','Laptop',120000, date_trunc('month', now()) - interval '10 days','Ravi'),
 ('South','Phone', 45000,  date_trunc('month', now()) - interval '12 days','Ravi'),
 ('North','Laptop',98000,  date_trunc('month', now()) - interval '8 days','Anita'),
 ('East','Tablet', 30000,  date_trunc('month', now()) - interval '15 days','Kiran'),
 ('West','Phone',  52000,  date_trunc('month', now()) - interval '5 days','Meena');
