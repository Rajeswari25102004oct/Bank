INSERT INTO users (email, full_name, password_hash)
VALUES ('raj@test.com','Raj Kumar','hashedpassword');
SELECT * FROM users;
INSERT INTO account_applications(user_id, phone, address, status)VALUES(1,'9876543210','Vijayawada, India','submitted');
SELECT * FROM account_applications;
INSERT INTO kyc_document(application_id, doc_type, original_filename, stored_path)VALUES(1,'aadhaar','aadhaar.pdf','/uploads/aadhaar.pdf');
INSERT INTO iris_captures(application_id, stored_path)VALUES(1,'/iris/scan1.png');
SELECT * FROM account_applications;
SELECT *FROM account_applications WHERE status = 'pending_officer';
SELECT a.id,u.full_name,a.phone,a.address,a.ai_result,a.ai_reason FROM account_applications a
JOIN users u ON a.user_id = u.id WHERE a.status = 'pending_officer';
UPDATE account_applications SET status = 'approved',officer_decision = 'approved'WHERE id = 4;
SELECT id, user_id, status, officer_decision FROM account_applications;