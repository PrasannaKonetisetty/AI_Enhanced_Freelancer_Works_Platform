-- View projects with client details
SELECT p.id,p.title,p.category,p.status,u.full_name AS client_name
FROM projects p JOIN users u ON u.id=p.client_id;

-- View applications with project and freelancer details
SELECT a.id,p.title,u.full_name AS freelancer_name,a.status,a.created_at
FROM applications a
JOIN projects p ON p.id=a.project_id
JOIN users u ON u.id=a.freelancer_id
ORDER BY a.created_at DESC;

-- Count applications per project
SELECT p.id,p.title,COUNT(a.id) AS application_count
FROM projects p LEFT JOIN applications a ON a.project_id=p.id
GROUP BY p.id,p.title ORDER BY application_count DESC;
