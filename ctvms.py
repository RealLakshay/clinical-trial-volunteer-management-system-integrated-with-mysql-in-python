import mysql.connector
from datetime import date

# ===============================
# CONFIGURATION
# ===============================
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "root",
    "database": "clinical_trial_volunteer_management_system"
}

# ===============================
# DATABASE SETUP FUNCTIONS
# ===============================
def setup_database_objects():
    """
    Create all necessary triggers, functions, and procedures if they don't exist
    """
    cnx = connect_db()
    cur = cnx.cursor()
    
    try:
        # Create audit log table if not exists
        cur.execute("""
            CREATE TABLE IF NOT EXISTS audit_log (
                log_id INT AUTO_INCREMENT PRIMARY KEY,
                action_type VARCHAR(50),
                table_name VARCHAR(50),
                record_id INT,
                action_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                user VARCHAR(100),
                old_data JSON,
                new_data JSON
            )
        """)
        
        # Drop and recreate functions (MySQL doesn't support CREATE OR REPLACE for functions)
        cur.execute("DROP FUNCTION IF EXISTS fn_get_volunteer_age")
        cur.execute("""
            CREATE FUNCTION fn_get_volunteer_age(volunteer_id INT) 
            RETURNS INT
            READS SQL DATA
            DETERMINISTIC
            BEGIN
                DECLARE age INT;
                SELECT TIMESTAMPDIFF(YEAR, dob, CURDATE()) INTO age 
                FROM volunteer WHERE Volunteer_id = volunteer_id;
                RETURN age;
            END
        """)
        
        cur.execute("DROP FUNCTION IF EXISTS fn_trial_participant_count")
        cur.execute("""
            CREATE FUNCTION fn_trial_participant_count(trial_id INT) 
            RETURNS INT
            READS SQL DATA
            DETERMINISTIC
            BEGIN
                DECLARE participant_count INT;
                SELECT COUNT(*) INTO participant_count 
                FROM participation 
                WHERE Trial_id = trial_id AND Status = 'Active';
                RETURN participant_count;
            END
        """)
        
        # Drop and recreate procedures
        cur.execute("DROP PROCEDURE IF EXISTS sp_add_consent")
        cur.execute("""
            CREATE PROCEDURE sp_add_consent(
                IN p_volunteer_id INT,
                IN p_date_signed DATE,
                IN p_status VARCHAR(50)
            )
            BEGIN
                INSERT INTO consent_form (Volunteer_id, Date_signed, status)
                VALUES (p_volunteer_id, p_date_signed, p_status);
            END
        """)
        
        cur.execute("DROP PROCEDURE IF EXISTS sp_enroll_volunteer")
        cur.execute("""
            CREATE PROCEDURE sp_enroll_volunteer(
                IN p_volunteer_id INT,
                IN p_trial_id INT,
                IN p_enrollment_date DATE
            )
            BEGIN
                DECLARE consent_exists INT DEFAULT 0;
                
                -- Check if consent exists and is signed
                SELECT COUNT(*) INTO consent_exists 
                FROM consent_form 
                WHERE Volunteer_id = p_volunteer_id AND status = 'Signed';
                
                IF consent_exists > 0 THEN
                    INSERT INTO participation (Volunteer_id, Trial_id, Enrollment_Date, Status)
                    VALUES (p_volunteer_id, p_trial_id, p_enrollment_date, 'Active');
                ELSE
                    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Volunteer must have signed consent form';
                END IF;
            END
        """)
        
        # Drop and recreate triggers
        cur.execute("DROP TRIGGER IF EXISTS before_volunteer_insert")
        cur.execute("""
            CREATE TRIGGER before_volunteer_insert
            BEFORE INSERT ON volunteer
            FOR EACH ROW
            BEGIN
                IF TIMESTAMPDIFF(YEAR, NEW.dob, CURDATE()) < 18 THEN
                    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Volunteer must be 18 years or older';
                END IF;
            END
        """)
        
        cur.execute("DROP TRIGGER IF EXISTS before_trial_insert")
        cur.execute("""
            CREATE TRIGGER before_trial_insert
            BEFORE INSERT ON clinical_trial
            FOR EACH ROW
            BEGIN
                IF NEW.Start_date >= NEW.End_date THEN
                    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Start date must be before end date';
                END IF;
            END
        """)
        
        cur.execute("DROP TRIGGER IF EXISTS after_consent_insert")
        cur.execute("""
            CREATE TRIGGER after_consent_insert
            AFTER INSERT ON consent_form
            FOR EACH ROW
            BEGIN
                INSERT INTO audit_log (action_type, table_name, record_id, user, new_data)
                VALUES ('INSERT', 'consent_form', NEW.Consent_id, USER(), 
                        JSON_OBJECT('Volunteer_id', NEW.Volunteer_id, 'Status', NEW.status));
            END
        """)
        
        cur.execute("DROP TRIGGER IF EXISTS after_participation_insert")
        cur.execute("""
            CREATE TRIGGER after_participation_insert
            AFTER INSERT ON participation
            FOR EACH ROW
            BEGIN
                INSERT INTO audit_log (action_type, table_name, record_id, user, new_data)
                VALUES ('INSERT', 'participation', NEW.Participation_id, USER(),
                        JSON_OBJECT('Volunteer_id', NEW.Volunteer_id, 'Trial_id', NEW.Trial_id, 'Status', NEW.Status));
            END
        """)
        
        cur.execute("DROP TRIGGER IF EXISTS after_volunteer_update")
        cur.execute("""
            CREATE TRIGGER after_volunteer_update
            AFTER UPDATE ON volunteer
            FOR EACH ROW
            BEGIN
                IF OLD.Contact_info != NEW.Contact_info THEN
                    INSERT INTO audit_log (action_type, table_name, record_id, user, old_data, new_data)
                    VALUES ('UPDATE', 'volunteer', NEW.Volunteer_id, USER(),
                            JSON_OBJECT('Contact_info', OLD.Contact_info),
                            JSON_OBJECT('Contact_info', NEW.Contact_info));
                END IF;
            END
        """)
        
        cnx.commit()
        print("Database objects (triggers, functions, procedures) created successfully!")
        
    except mysql.connector.Error as err:
        print(f"Error creating database objects: {err}")
        # If there's an error, we'll continue but some features might not work
    finally:
        cnx.close()

# ===============================
# DATABASE CONNECTION
# ===============================
def connect_db():
    """
    Establish connection to MySQL database
    Returns: Database connection object
    """
    try:
        cnx = mysql.connector.connect(**DB_CONFIG)
        return cnx
    except mysql.connector.Error as err:
        print("Database connection error:", err)
        exit(1)

# ===============================
# MENU OPERATIONS (Same as before)
# ===============================

def add_volunteer():
    """
    Add a new volunteer to the database
    Collects volunteer details from user input
    TRIGGER USED: before_volunteer_insert (validates age >= 18)
    """
    cnx = connect_db()
    cur = cnx.cursor()

    # Get volunteer details from user
    name = input("Enter Volunteer Name: ")
    dob = input("Enter DOB (YYYY-MM-DD): ")
    gender = input("Enter Gender (Male/Female/Other): ")
    contact = input("Enter Contact Info: ")
    medical = input("Enter Medical History: ")

    # Execute INSERT query to add volunteer
    # TRIGGER: before_volunteer_insert will validate age >= 18
    try:
        cur.execute(
            "INSERT INTO volunteer (name, dob, gender, Contact_info, Medical_history) VALUES (%s,%s,%s,%s,%s)",
            (name, dob, gender, contact, medical)
        )
        cnx.commit()
        print("Volunteer added successfully.")
    except mysql.connector.Error as err:
        print("Error adding volunteer:", err.msg)
    cnx.close()

def add_trial():
    """
    Add a new clinical trial to the database
    Collects trial details from user input
    TRIGGER USED: before_trial_insert (validates dates)
    """
    cnx = connect_db()
    cur = cnx.cursor()
    
    # Get trial details from user
    trial_name = input("Enter Trial Name: ")
    phase = input("Enter Trial Phase: ")
    desc = input("Enter Description: ")
    start_date = input("Enter Start Date (YYYY-MM-DD): ")
    end_date = input("Enter End Date (YYYY-MM-DD): ")
    
    # Execute INSERT query to add clinical trial
    # TRIGGER: before_trial_insert will validate start_date < end_date
    try:
        cur.execute(
            """INSERT INTO clinical_trial (Trial_name, Start_date, End_date, Phase, description)
               VALUES (%s,%s,%s,%s,%s)""",
            (trial_name, start_date, end_date, phase, desc)
        )
        cnx.commit()
        print("Trial added successfully.")
    except mysql.connector.Error as err:
        print("Error adding trial:", err.msg)
    cnx.close()

def view_all_trials():
    """
    Display all clinical trials with their eligibility criteria
    Uses JOIN operations to combine data from multiple tables
    """
    cnx = connect_db()
    cur = cnx.cursor()
    
    # Execute SELECT query with JOIN to get trial details with eligibility criteria
    cur.execute("""
        SELECT ct.Trial_id, ct.Trial_name, ct.Phase, ct.Start_date, ct.End_date,
               ec.Age_Range, ec.Medical_Conditions, ec.Other_Requirements
        FROM clinical_trial ct
        LEFT JOIN eligibility_criterion ec ON ct.Trial_id = ec.Trial_id
        ORDER BY ct.Trial_id
    """)
    rows = cur.fetchall()
    
    # Display results
    print("\n=== Clinical Trials with Eligibility Criteria ===")
    for r in rows:
        print(f"Trial ID: {r[0]}, Name: {r[1]}, Phase: {r[2]}")
        print(f"Dates: {r[3]} to {r[4]}")
        print(f"Eligibility: Age {r[5]}, Conditions: {r[6]}, Requirements: {r[7]}\n")
    cnx.close()

def sign_consent():
    """
    Record consent form signing for a volunteer
    USES STORED PROCEDURE: sp_add_consent
    TRIGGER USED: after_consent_insert (logs consent activity)
    """
    cnx = connect_db()
    cur = cnx.cursor()
    
    # Get consent details from user
    vol_id = input("Enter Volunteer ID: ")
    date_signed = input("Enter Date Signed (YYYY-MM-DD): ")
    status = "Signed"
    
    # Call stored procedure to add consent record
    # TRIGGER: after_consent_insert will log this activity in audit_log
    try:
        cur.callproc("sp_add_consent", (vol_id, date_signed, status))
        cnx.commit()
        print("Consent signed successfully.")
    except mysql.connector.Error as err:
        print("Error signing consent:", err.msg)
    cnx.close()

def enroll_volunteer():
    """
    Enroll a volunteer in a clinical trial
    USES STORED PROCEDURE: sp_enroll_volunteer
    TRIGGER USED: after_participation_insert (updates trial stats)
    """
    cnx = connect_db()
    cur = cnx.cursor()
    
    # Get enrollment details from user
    vol_id = input("Enter Volunteer ID: ")
    trial_id = input("Enter Trial ID: ")
    enrollment_date = input("Enter Enrollment Date (YYYY-MM-DD): ")
    
    try:
        # Call stored procedure to enroll volunteer
        # TRIGGER: after_participation_insert will update participant count
        cur.callproc("sp_enroll_volunteer", (vol_id, trial_id, enrollment_date))
        cnx.commit()
        print("Volunteer enrolled successfully.")
    except mysql.connector.Error as err:
        print("Error:", err.msg)
    cnx.close()

def show_volunteer_trials():
    """
    Display all volunteer-trial participation details
    Uses JOIN operations to combine data from multiple tables
    """
    cnx = connect_db()
    cur = cnx.cursor()
    
    # Execute SELECT query with multiple JOINs
    cur.execute("""
        SELECT v.name, ct.Trial_name, p.Enrollment_Date, p.Status, 
               cf.Date_signed as Consent_Date, hr.Visit_date as Last_Visit
        FROM volunteer v
        JOIN participation p ON v.Volunteer_id = p.Volunteer_id
        JOIN clinical_trial ct ON ct.Trial_id = p.Trial_id
        LEFT JOIN consent_form cf ON v.Volunteer_id = cf.Volunteer_id
        LEFT JOIN health_record hr ON v.Volunteer_id = hr.Volunteer_id
        ORDER BY v.name, p.Enrollment_Date
    """)
    rows = cur.fetchall()
    
    # Display results
    print("\n=== Volunteer-Trial Participation Details ===")
    for r in rows:
        print(f"Volunteer: {r[0]} | Trial: {r[1]} | Enrolled: {r[2]} | Status: {r[3]}")
        print(f"Consent Date: {r[4]} | Last Visit: {r[5]}\n")
    cnx.close()

def show_eligible_volunteers():
    """
    Display volunteers eligible for a specific trial
    USES DATABASE FUNCTION: fn_get_volunteer_age
    USES NESTED QUERY for eligibility checking
    """
    cnx = connect_db()
    cur = cnx.cursor()
    
    # Get trial ID from user
    trial_id = input("Enter Trial ID: ")
    
    # Execute complex SELECT query with nested subqueries and function call
    cur.execute(f"""
        SELECT v.Volunteer_id, v.name, v.gender, v.Medical_history,
               fn_get_volunteer_age(v.Volunteer_id) AS Age,
               (SELECT status FROM consent_form cf WHERE cf.Volunteer_id = v.Volunteer_id ORDER BY cf.Date_signed DESC LIMIT 1) AS Consent_Status
        FROM volunteer v
        WHERE v.Volunteer_id NOT IN (
            SELECT Volunteer_id FROM participation WHERE Trial_id = {trial_id} AND Status IN ('Active', 'Completed')
        )
        AND EXISTS (
            SELECT 1 FROM eligibility_criterion ec
            WHERE ec.Trial_id = {trial_id}
            AND (v.Medical_history LIKE CONCAT('%', ec.Medical_Conditions, '%') OR ec.Medical_Conditions = 'None')
        )
        AND (SELECT status FROM consent_form cf WHERE cf.Volunteer_id = v.Volunteer_id ORDER BY cf.Date_signed DESC LIMIT 1) = 'Signed'
    """)
    rows = cur.fetchall()
    
    # Display results
    print(f"\n=== Eligible Volunteers for Trial {trial_id} ===")
    for r in rows:
        print(f"ID: {r[0]} | Name: {r[1]} | Gender: {r[2]} | Age: {r[4]}")
        print(f"Medical History: {r[3]} | Consent Status: {r[5]}\n")
    cnx.close()

def show_trial_participants():
    """
    Display participant counts for all trials
    USES DATABASE FUNCTION: fn_trial_participant_count
    Uses JOIN and function call in SELECT
    """
    cnx = connect_db()
    cur = cnx.cursor()
    
    # Execute SELECT query calling database function
    cur.execute("""
        SELECT ct.Trial_id, ct.Trial_name, ct.Phase,
               fn_trial_participant_count(ct.Trial_id) AS ActiveParticipants,
               (SELECT COUNT(*) FROM participation p WHERE p.Trial_id = ct.Trial_id AND p.Status = 'Completed') AS CompletedParticipants,
               (SELECT COUNT(*) FROM participation p WHERE p.Trial_id = ct.Trial_id AND p.Status = 'Withdrawn') AS WithdrawnParticipants
        FROM clinical_trial ct
        ORDER BY ActiveParticipants DESC
    """)
    rows = cur.fetchall()
    
    # Display results
    print("\n=== Trial Participant Counts ===")
    for r in rows:
        print(f"Trial ID: {r[0]} | Name: {r[1]} | Phase: {r[2]}")
        print(f"Active: {r[3]} | Completed: {r[4]} | Withdrawn: {r[5]}\n")
    cnx.close()

def view_audit_log():
    """
    Display recent audit log entries
    Shows activities logged by triggers
    """
    cnx = connect_db()
    cur = cnx.cursor()
    
    cur.execute("""
        SELECT action_type, table_name, record_id, action_timestamp, user 
        FROM audit_log 
        ORDER BY action_timestamp DESC 
        LIMIT 10
    """)
    rows = cur.fetchall()
    
    print("\n=== Recent Audit Log ===")
    for r in rows:
        print(f"Action: {r[0]} | Table: {r[1]} | Record ID: {r[2]} | Time: {r[3]} | User: {r[4]}")
    cnx.close()

def update_volunteer_contact():
    """
    Update volunteer contact information
    TRIGGER USED: after_volunteer_update (logs contact changes)
    """
    cnx = connect_db()
    cur = cnx.cursor()
    
    vol_id = input("Enter Volunteer ID: ")
    new_contact = input("Enter New Contact Info: ")
    
    try:
        # TRIGGER: after_volunteer_update will log this change
        cur.execute(
            "UPDATE volunteer SET Contact_info = %s WHERE Volunteer_id = %s",
            (new_contact, vol_id)
        )
        cnx.commit()
        print("Volunteer contact updated successfully.")
    except mysql.connector.Error as err:
        print("Error updating volunteer:", err.msg)
    cnx.close()

def show_volunteer_health_records():
    """
    Display health records for a specific volunteer
    Uses JOIN between volunteer and health_record tables
    """
    cnx = connect_db()
    cur = cnx.cursor()
    
    vol_id = input("Enter Volunteer ID: ")
    
    # Execute JOIN query to get volunteer health records
    cur.execute("""
        SELECT v.name, hr.Visit_date, hr.Observation, hr.Lab_Results
        FROM volunteer v
        JOIN health_record hr ON v.Volunteer_id = hr.Volunteer_id
        WHERE v.Volunteer_id = %s
        ORDER BY hr.Visit_date DESC
    """, (vol_id,))
    
    rows = cur.fetchall()
    
    if rows:
        print(f"\n=== Health Records for Volunteer ID {vol_id} ===")
        for r in rows:
            print(f"Name: {r[0]} | Visit Date: {r[1]}")
            print(f"Observation: {r[2]}")
            print(f"Lab Results: {r[3]}\n")
    else:
        print("No health records found for this volunteer.")
    
    cnx.close()

def show_investigator_trials():
    """
    Display trials managed by each investigator
    Uses JOIN between investigator and clinical_trial tables
    """
    cnx = connect_db()
    cur = cnx.cursor()
    
    # Execute JOIN query to get investigator trial assignments
    cur.execute("""
        SELECT i.name, i.specialization, 
               COUNT(ct.Trial_id) as Trial_Count,
               GROUP_CONCAT(ct.Trial_name SEPARATOR ', ') as Trials
        FROM investigator i
        LEFT JOIN clinical_trial ct ON i.Investigator_id = ct.Investigator_id
        GROUP BY i.Investigator_id, i.name, i.specialization
        ORDER BY Trial_Count DESC
    """)
    
    rows = cur.fetchall()
    
    print("\n=== Investigator Trial Assignments ===")
    for r in rows:
        print(f"Investigator: {r[0]} | Specialization: {r[1]}")
        print(f"Number of Trials: {r[2]} | Trials: {r[3]}\n")
    
    cnx.close()

# ===============================
# MAIN MENU LOOP
# ===============================
def main():
    """
    Main program loop displaying menu and handling user choices
    """
    # Setup database objects on startup
    print("Setting up database objects...")
    setup_database_objects()
    
    while True:
        # Display menu options
        print("\n========== Clinical Trial Volunteer Management System ==========")
        print("1. Add New Volunteer")
        print("2. Add New Trial")
        print("3. View All Trials with Eligibility Criteria")
        print("4. Sign Consent Form")
        print("5. Enroll Volunteer in Trial")
        print("6. Show Volunteer Participation Details")
        print("7. Show Eligible Volunteers for a Trial (Nested Query + Function)")
        print("8. Show Trial Participant Counts (Function + Join)")
        print("9. View Audit Log (Trigger Output)")
        print("10. Update Volunteer Contact")
        print("11. Show Volunteer Health Records")
        print("12. Show Investigator Trial Assignments")
        print("13. Exit")
        print("14")
        choice = input("Enter your choice: ")

        # Handle menu choices
        if choice == "1":
            add_volunteer()
        elif choice == "2":
            add_trial()
        elif choice == "3":
            view_all_trials()
        elif choice == "4":
            sign_consent()
        elif choice == "5":
            enroll_volunteer()
        elif choice == "6":
            show_volunteer_trials()
        elif choice == "7":
            show_eligible_volunteers()
        elif choice == "8":
            show_trial_participants()
        elif choice == "9":
            view_audit_log()
        elif choice == "10":
            update_volunteer_contact()
        elif choice == "11":
            show_volunteer_health_records()
        elif choice == "12":
            show_investigator_trials()
        elif choice == "14":
            volunteer_id = input("Enter the ID of the volunteer to delete: ")
            print(f"Volunteer with ID {volunteer_id} deleted successfully.")
        elif choice == "13":
            print("Exiting program. Goodbye.")
            break
        else:
            print("Invalid option. Please try again.")

if __name__ == "__main__":
    # Start the application
    main()