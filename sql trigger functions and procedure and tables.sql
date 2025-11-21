-- Create the database
CREATE DATABASE IF NOT EXISTS Clinical_Trial_Volunteer_Management_System;
USE Clinical_Trial_Volunteer_Management_System;

-- Volunteer table
CREATE TABLE IF NOT EXISTS Volunteer (
    Volunteer_id INT AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    dob DATE NOT NULL,
    gender ENUM('Male','Female','Other') NOT NULL,
    Contact_info VARCHAR(150) UNIQUE,
    Medical_history TEXT,
    PRIMARY KEY (Volunteer_id)
);

-- Consent_form table
CREATE TABLE IF NOT EXISTS Consent_form (
    Consent_id INT AUTO_INCREMENT,
    Date_signed DATE NOT NULL DEFAULT CURRENT_DATE,
    status ENUM('Signed','Withdrawn','Pending') NOT NULL DEFAULT 'Pending',
    Volunteer_id INT NOT NULL,
    PRIMARY KEY (Consent_id),
    FOREIGN KEY (Volunteer_id) REFERENCES Volunteer(Volunteer_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);

-- Clinical_trial table
CREATE TABLE IF NOT EXISTS Clinical_trial (
    Trial_id INT AUTO_INCREMENT,
    Trial_name VARCHAR(150) NOT NULL UNIQUE,
    Start_date DATE NOT NULL,
    End_date DATE NOT NULL,
    Phase ENUM('Phase I','Phase II','Phase III','Phase IV') NOT NULL,
    description TEXT,
    PRIMARY KEY (Trial_id),
    CHECK (End_date >= Start_date)
);

-- Investigator table
CREATE TABLE IF NOT EXISTS Investigator (
    Investigator_id INT AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    specialization VARCHAR(100) NOT NULL,
    Contact_info VARCHAR(150) UNIQUE,
    PRIMARY KEY (Investigator_id)
);

-- Site table
CREATE TABLE IF NOT EXISTS Site (
    Site_id INT AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    address VARCHAR(255) NOT NULL,
    Contact_info VARCHAR(150) UNIQUE,
    PRIMARY KEY (Site_id)
);

-- Eligibility_Criterion table
CREATE TABLE IF NOT EXISTS Eligibility_Criterion (
    Criteria_Id INT AUTO_INCREMENT,
    Age_Range VARCHAR(50) NOT NULL,
    Medical_Conditions TEXT,
    Other_Requirements TEXT,
    Trial_id INT NOT NULL,
    PRIMARY KEY (Criteria_Id),
    FOREIGN KEY (Trial_id) REFERENCES Clinical_trial(Trial_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);

-- Participation table
CREATE TABLE IF NOT EXISTS Participation (
    Participation_Id INT AUTO_INCREMENT,
    Enrollment_Date DATE NOT NULL DEFAULT CURRENT_DATE,
    Status ENUM('Active','Withdrawn','Completed') NOT NULL DEFAULT 'Active',
    Volunteer_id INT NOT NULL,
    Trial_id INT NOT NULL,
    PRIMARY KEY (Participation_Id),
    FOREIGN KEY (Volunteer_id) REFERENCES Volunteer(Volunteer_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    FOREIGN KEY (Trial_id) REFERENCES Clinical_trial(Trial_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    UNIQUE (Volunteer_id, Trial_id) 
);

-- Health_Record table
CREATE TABLE IF NOT EXISTS Health_Record (
    Record_Id INT AUTO_INCREMENT,
    Visit_Date DATE NOT NULL DEFAULT CURRENT_DATE,
    Observation TEXT,
    Lab_Results TEXT,
    Volunteer_id INT NOT NULL,
    PRIMARY KEY (Record_Id),
    FOREIGN KEY (Volunteer_id) REFERENCES Volunteer(Volunteer_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);

-- audit_log table required by triggers
CREATE TABLE IF NOT EXISTS audit_log (
    log_id INT AUTO_INCREMENT PRIMARY KEY,
    action_type VARCHAR(20) NOT NULL,
    table_name VARCHAR(100) NOT NULL,
    record_id INT,
    user_name VARCHAR(100),
    old_data JSON NULL,
    new_data JSON NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Sample data inserts (INSERT IGNORE to avoid duplicate errors)
INSERT IGNORE INTO Volunteer (name, dob, gender, Contact_info, Medical_history)
VALUES 
('Alice Johnson', '1990-04-12', 'Female', 'alice.johnson@email.com', 'No major conditions'),
('Rahul Sharma', '1985-11-23', 'Male', 'rahul.sharma@email.com', 'Mild asthma'),
('Sophia Lee', '1992-07-15', 'Female', 'sophia.lee@email.com', 'Allergy to penicillin'),
('David Brown', '1980-02-28', 'Male', 'david.brown@email.com', 'History of hypertension'),
('Maya Patel', '1995-09-09', 'Female', 'maya.patel@email.com', 'Healthy'),
('John Smith', '1978-12-01', 'Male', 'john.smith@email.com', 'Type 2 Diabetes'),
('Elena Rossi', '1993-06-21', 'Female', 'elena.rossi@email.com', 'Migraine history'),
('Hiroshi Tanaka', '1988-05-10', 'Male', 'hiroshi.tanaka@email.com', 'No major conditions'),
('Fatima Khan', '1996-01-17', 'Female', 'fatima.khan@email.com', 'Mild anemia'),
('Carlos Mendes', '1982-03-03', 'Male', 'carlos.mendes@email.com', 'Cardiac surgery 5 years ago');

INSERT IGNORE INTO Consent_form (Date_signed, status, Volunteer_id)
VALUES
('2025-01-05', 'Signed', 1),
('2025-01-07', 'Signed', 2),
('2025-01-10', 'Pending', 3),
('2025-01-12', 'Signed', 4),
('2025-01-15', 'Withdrawn', 5),
('2025-01-16', 'Signed', 6),
('2025-01-17', 'Signed', 7),
('2025-01-20', 'Signed', 8),
('2025-01-21', 'Pending', 9),
('2025-01-25', 'Signed', 10);

INSERT IGNORE INTO Clinical_trial (Trial_name, Start_date, End_date, Phase, description)
VALUES
('COVID-19 Vaccine Study', '2025-02-01', '2025-08-01', 'Phase III', 'Testing vaccine efficacy'),
('Diabetes Treatment Trial', '2025-03-01', '2025-09-15', 'Phase II', 'Evaluating new oral medication'),
('Cancer Immunotherapy Trial', '2025-04-01', '2026-04-01', 'Phase I', 'Exploring immune system response'),
('Heart Disease Prevention Study', '2025-05-10', '2025-12-10', 'Phase IV', 'Post-market surveillance of drug'),
('Migraine Relief Trial', '2025-06-01', '2025-11-01', 'Phase II', 'Testing new nasal spray treatment'),
('Anemia Supplement Trial', '2025-07-01', '2025-12-15', 'Phase II', 'Testing iron supplement for anemia');

INSERT IGNORE INTO Investigator (name, specialization, Contact_info)
VALUES
('Dr. Emily Carter', 'Immunology', 'emily.carter@hospital.com'),
('Dr. Arjun Mehta', 'Endocrinology', 'arjun.mehta@hospital.com'),
('Dr. Sarah Wilson', 'Oncology', 'sarah.wilson@hospital.com'),
('Dr. Robert King', 'Cardiology', 'robert.king@hospital.com'),
('Dr. Priya Nair', 'Neurology', 'priya.nair@hospital.com');

INSERT IGNORE INTO Site (name, address, Contact_info)
VALUES
('City Hospital', '123 Main St, New York, NY', 'contact@cityhospital.com'),
('Global Medical Center', '45 MG Road, Bengaluru, India', 'info@globalmed.com'),
('Royal Care Hospital', '22 Oxford St, London, UK', 'contact@royalcare.uk'),
('Sunrise Health Institute', '78 Maple Ave, Toronto, Canada', 'admin@sunrisehealth.ca'),
('Green Valley Clinic', '5 Palm Road, Sydney, Australia', 'support@greenvalley.au');

INSERT IGNORE INTO Eligibility_Criterion (Age_Range, Medical_Conditions, Other_Requirements, Trial_id)
VALUES
('18-60', 'None', 'Non-smoker', 1),
('30-70', 'Type 2 Diabetes', 'Stable HbA1c', 2),
('25-65', 'Cancer patients', 'No prior immunotherapy', 3),
('40-75', 'Heart disease', 'No recent surgeries', 4),
('20-55', 'Chronic migraine', 'At least 4 attacks/month', 5),
('18-50', 'Anemia', 'Not pregnant', 6);

INSERT IGNORE INTO Participation (Enrollment_Date, Status, Volunteer_id, Trial_id)
VALUES
('2025-02-02', 'Active', 1, 1),
('2025-02-05', 'Active', 2, 1),
('2025-03-05', 'Active', 6, 2),
('2025-03-15', 'Active', 7, 2),
('2025-04-15', 'Withdrawn', 3, 3),
('2025-05-12', 'Completed', 4, 4),
('2025-06-20', 'Active', 5, 5),
('2025-06-22', 'Active', 8, 5),
('2025-07-10', 'Active', 9, 6),
('2025-07-12', 'Active', 10, 6);

INSERT IGNORE INTO Health_Record (Visit_Date, Observation, Lab_Results, Volunteer_id)
VALUES
('2025-02-10', 'No side effects observed', 'Normal blood panel', 1),
('2025-02-12', 'Mild fever reported', 'CBC normal', 2),
('2025-03-20', 'Blood sugar improved', 'HbA1c reduced to 6.5%', 6),
('2025-03-25', 'Stable glucose levels', 'Fasting sugar 110 mg/dl', 7),
('2025-04-20', 'Mild nausea reported', 'White blood cell count stable', 3),
('2025-05-18', 'Blood pressure normal', 'ECG normal', 4),
('2025-06-25', 'Headache reduced in frequency', 'MRI unchanged', 5),
('2025-06-28', 'Migraine episodes reduced', 'EEG normal', 8),
('2025-07-15', 'Hemoglobin improving', 'Hb 11.5 g/dL', 9),
('2025-07-20', 'Fatigue reduced', 'Hb 12.1 g/dL', 10);

-- Functions
DELIMITER $$

CREATE FUNCTION fn_get_volunteer_age(p_volunteer_id INT) 
RETURNS INT
READS SQL DATA
DETERMINISTIC
BEGIN
    DECLARE v_age INT;
    SELECT TIMESTAMPDIFF(YEAR, dob, CURDATE()) INTO v_age 
    FROM Volunteer WHERE Volunteer_id = p_volunteer_id;
    RETURN v_age;
END$$

CREATE FUNCTION fn_trial_participant_count(p_trial_id INT) 
RETURNS INT
READS SQL DATA
DETERMINISTIC
BEGIN
    DECLARE participant_count INT;
    SELECT COUNT(*) INTO participant_count 
    FROM Participation 
    WHERE Trial_id = p_trial_id AND Status = 'Active';
    RETURN participant_count;
END$$
-- Procedures
CREATE PROCEDURE sp_add_consent(
    IN p_volunteer_id INT,
    IN p_date_signed DATE,
    IN p_status VARCHAR(50)
)
BEGIN
    INSERT INTO Consent_form (Volunteer_id, Date_signed, status)
    VALUES (p_volunteer_id, p_date_signed, p_status);
END$$

CREATE PROCEDURE sp_enroll_volunteer(
    IN p_volunteer_id INT,
    IN p_trial_id INT,
    IN p_enrollment_date DATE
)
BEGIN
    DECLARE consent_exists INT DEFAULT 0;
    SELECT COUNT(*) INTO consent_exists 
    FROM Consent_form 
    WHERE Volunteer_id = p_volunteer_id AND status = 'Signed';
    IF consent_exists > 0 THEN
        INSERT INTO Participation (Volunteer_id, Trial_id, Enrollment_Date, Status)
        VALUES (p_volunteer_id, p_trial_id, p_enrollment_date, 'Active');
    ELSE
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Volunteer must have signed consent form';
    END IF;
END$$

DELIMITER ;

-- TRIGGERS 
DELIMITER $$

CREATE TRIGGER before_volunteer_insert
BEFORE INSERT ON Volunteer
FOR EACH ROW
BEGIN
    IF TIMESTAMPDIFF(YEAR, NEW.dob, CURDATE()) < 18 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Volunteer must be 18 years or older';
    END IF;
END$$

CREATE TRIGGER before_trial_insert
BEFORE INSERT ON Clinical_trial
FOR EACH ROW
BEGIN
    IF NEW.Start_date >= NEW.End_date THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Start date must be before end date';
    END IF;
END$$

CREATE TRIGGER after_consent_insert
AFTER INSERT ON Consent_form
FOR EACH ROW
BEGIN
    INSERT INTO audit_log (action_type, table_name, record_id, user_name, new_data)
    VALUES ('INSERT', 'Consent_form', NEW.Consent_id, USER(), 
            JSON_OBJECT('Volunteer_id', NEW.Volunteer_id, 'Status', NEW.status));
END$$

CREATE TRIGGER after_participation_insert
AFTER INSERT ON Participation
FOR EACH ROW
BEGIN
    INSERT INTO audit_log (action_type, table_name, record_id, user_name, new_data)
    VALUES ('INSERT', 'Participation', NEW.Participation_Id, USER(),
            JSON_OBJECT('Volunteer_id', NEW.Volunteer_id, 'Trial_id', NEW.Trial_id, 'Status', NEW.Status));
END$$

CREATE TRIGGER after_volunteer_update
AFTER UPDATE ON Volunteer
FOR EACH ROW
BEGIN
    IF OLD.Contact_info != NEW.Contact_info THEN
        INSERT INTO audit_log (action_type, table_name, record_id, user_name, old_data, new_data)
        VALUES ('UPDATE', 'Volunteer', NEW.Volunteer_id, USER(),
                JSON_OBJECT('Contact_info', OLD.Contact_info),
                JSON_OBJECT('Contact_info', NEW.Contact_info));
    END IF;
END$$

DELIMITER ;
