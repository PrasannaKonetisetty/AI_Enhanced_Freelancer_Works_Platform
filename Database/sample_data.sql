-- Synthetic sample data only. Password hashes below are placeholders and cannot be used to log in.
-- Recommended: create test users through the application's Register page so passwords are hashed correctly.
INSERT INTO users (full_name,email,password_hash,role) VALUES
('Sample Freelancer','freelancer@example.test','NOT_A_LOGIN_HASH','freelancer'),
('Sample Client','client@example.test','NOT_A_LOGIN_HASH','client')
ON CONFLICT (email) DO NOTHING;
INSERT INTO freelancer_profiles (user_id,headline,bio,skills,experience_years,availability)
SELECT id,'Junior Python Developer','Synthetic sample profile for testing.','Python, FastAPI, PostgreSQL',1,'Available'
FROM users WHERE email='freelancer@example.test'
ON CONFLICT (user_id) DO NOTHING;
INSERT INTO client_profiles (user_id,company_name,about)
SELECT id,'Sample Studio','Synthetic sample client organization.'
FROM users WHERE email='client@example.test'
ON CONFLICT (user_id) DO NOTHING;
INSERT INTO projects (client_id,title,description,category,required_skills,budget_min,budget_max,duration,status)
SELECT id,'Build a small REST API','Create a learning project API with authentication and CRUD endpoints.','Web Development','Python, FastAPI, PostgreSQL',5000,12000,'2 weeks','open'
FROM users WHERE email='client@example.test'
AND NOT EXISTS (SELECT 1 FROM projects WHERE title='Build a small REST API');
