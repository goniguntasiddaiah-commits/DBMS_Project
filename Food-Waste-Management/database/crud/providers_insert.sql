
SET VERIFY OFF

ACCEPT p_id NUMBER PROMPT 'Provider ID: '
ACCEPT p_name CHAR PROMPT 'Provider Name: '
ACCEPT p_type CHAR PROMPT 'Provider Type: '
ACCEPT p_address CHAR PROMPT 'Address: '
ACCEPT p_city CHAR PROMPT 'City: '
ACCEPT p_contact CHAR PROMPT 'Contact: '

INSERT INTO PROVIDERS
    (PROVIDER_ID, NAME, TYPE, ADDRESS, CITY, CONTACT)
VALUES
    (&p_id, '&p_name', '&p_type', '&p_address',
     '&p_city', '&p_contact');

COMMIT;

SELECT *
FROM PROVIDERS
WHERE PROVIDER_ID = &p_id;
