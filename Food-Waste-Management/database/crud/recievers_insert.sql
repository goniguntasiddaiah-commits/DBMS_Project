
SET VERIFY OFF

ACCEPT r_id NUMBER PROMPT 'Receiver ID: '
ACCEPT r_name CHAR PROMPT 'Receiver Name: '
ACCEPT r_type CHAR PROMPT 'Receiver Type: '
ACCEPT r_city CHAR PROMPT 'City: '
ACCEPT r_contact CHAR PROMPT 'Contact: '

INSERT INTO RECEIVERS
    (RECEIVER_ID, NAME, TYPE, CITY, CONTACT)
VALUES
    (&r_id, '&r_name', '&r_type', '&r_city', '&r_contact');

COMMIT;

SELECT *
FROM RECEIVERS
WHERE RECEIVER_ID = &r_id;
