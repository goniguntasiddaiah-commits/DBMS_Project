
SET SERVEROUTPUT ON
SET VERIFY OFF

PROMPT 1. INSERT PROVIDER
PROMPT 2. INSERT RECEIVER / CLAIMER
PROMPT 3. CREATE CLAIM
PROMPT 4. UPDATE CLAIM STATUS
PROMPT 5. DELETE FOOD BY ID

ACCEPT choice NUMBER PROMPT 'Enter choice (1-5): '

-- OPTION 1: INSERT PROVIDER
-- Run this section when choice = 1

ACCEPT p_id NUMBER PROMPT 'Provider ID: '
ACCEPT p_name CHAR PROMPT 'Provider Name: '
ACCEPT p_type CHAR PROMPT 'Provider Type: '
ACCEPT p_address CHAR PROMPT 'Address: '
ACCEPT p_city CHAR PROMPT 'City: '
ACCEPT p_contact CHAR PROMPT 'Contact: '

INSERT INTO PROVIDERS
(PROVIDER_ID, NAME, TYPE, ADDRESS, CITY, CONTACT)
SELECT &p_id, '&p_name', '&p_type', '&p_address',
       '&p_city', '&p_contact'
FROM DUAL
WHERE &choice = 1;

-- OPTION 2: INSERT RECEIVER

ACCEPT r_id NUMBER PROMPT 'Receiver ID: '
ACCEPT r_name CHAR PROMPT 'Receiver Name: '
ACCEPT r_type CHAR PROMPT 'Receiver Type: '
ACCEPT r_city CHAR PROMPT 'Receiver City: '
ACCEPT r_contact CHAR PROMPT 'Receiver Contact: '

INSERT INTO RECEIVERS
(RECEIVER_ID, NAME, TYPE, CITY, CONTACT)
SELECT &r_id, '&r_name', '&r_type', '&r_city', '&r_contact'
FROM DUAL
WHERE &choice = 2;

-- OPTION 3: CREATE CLAIM

ACCEPT c_id NUMBER PROMPT 'Claim ID: '
ACCEPT f_id NUMBER PROMPT 'Existing Food ID: '
ACCEPT cr_id NUMBER PROMPT 'Existing Receiver ID: '

INSERT INTO CLAIMS
(CLAIM_ID, FOOD_ID, RECEIVER_ID, STATUS, TIMESTAMP)
SELECT &c_id, &f_id, &cr_id, 'Pending', SYSDATE
FROM DUAL
WHERE &choice = 3;

-- OPTION 4: UPDATE CLAIM STATUS

ACCEPT u_id NUMBER PROMPT 'Claim ID to update: '
ACCEPT u_status CHAR PROMPT 'New status (Pending/Approved): '

UPDATE CLAIMS
SET STATUS = '&u_status'
WHERE CLAIM_ID = &u_id
  AND &choice = 4
  AND UPPER('&u_status') IN ('PENDING', 'APPROVED');

-- OPTION 5: DELETE FOOD BY ID

ACCEPT d_id NUMBER PROMPT 'Food ID to delete: '

DELETE FROM FOOD_LISTINGS F
WHERE F.FOOD_ID = &d_id
  AND &choice = 5
  AND NOT EXISTS (
      SELECT 1
      FROM CLAIMS C
      WHERE C.FOOD_ID = F.FOOD_ID
  );

COMMIT;

PROMPT Operation script finished.
