import os
from datetime import date, datetime, time
import pandas as pd
import oracledb
import streamlit as st

st.set_page_config(page_title="Food Donation Insights & Management", layout="wide")
st.title("Food Donation Insights & Management")
st.caption("Oracle-backed food donation management")

# Connection settings are read from the same environment variables as the existing app.
@st.cache_resource(show_spinner=False)
def get_conn():
    user = os.getenv("ORACLE_USER")
    password = os.getenv("ORACLE_PASSWORD")
    dsn = os.getenv("ORACLE_DSN", "localhost:1521/FREEPDB1")
    if not user or not password:
        raise RuntimeError("Oracle credentials are not set. Set ORACLE_USER and ORACLE_PASSWORD in the terminal, then restart Streamlit.")
    return oracledb.connect(user=user, password=password, dsn=dsn)


def query(sql, params=None):
    conn = get_conn()
    with conn.cursor() as cur:
        cur.execute(sql, params or {})
        rows = cur.fetchall() if cur.description else []
        cols = [d[0] for d in cur.description] if cur.description else []
    return pd.DataFrame(rows, columns=cols)


def execute(sql, params=None):
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params or {})
            count = cur.rowcount
        conn.commit()
        return count
    except Exception:
        conn.rollback()
        raise


def safe_delete(sql, params, ok_msg, blocked_msg):
    """Run a DELETE; show a friendly message if Oracle blocks it because other records depend on it."""
    try:
        execute(sql, params)
    except oracledb.IntegrityError:
        st.error(blocked_msg)
        return
    st.success(ok_msg)
    st.rerun()


def next_id(table, column):
    allowed = {("PROVIDERS", "PROVIDER_ID"), ("FOOD_LISTINGS", "FOOD_ID"),
               ("RECEIVERS", "RECEIVER_ID"), ("CLAIMS", "CLAIM_ID")}
    key = (table.upper(), column.upper())
    if key not in allowed:
        raise ValueError("Unsupported table/ID column")
    return int(query(f"SELECT NVL(MAX({key[1]}), 0) + 1 AS N FROM {key[0]}").iloc[0]["N"])


def get_providers():
    return query("SELECT Provider_ID, Name, Type, Address, City, Contact FROM Providers ORDER BY Provider_ID")


def get_receivers():
    return query("SELECT Receiver_ID, Name, Type, City, Contact FROM Receivers ORDER BY Receiver_ID")


def get_listings():
    return query("""SELECT F.Food_ID, F.Food_Name, F.Quantity, F.Expiry_Date,
        F.Provider_ID, P.Name AS Provider_Name, P.City AS Provider_City,
        F.Provider_Type, F.Location, F.Food_Type, F.Meal_Type,
        F.Available_From, COALESCE(F.Available_Until, CAST(F.Expiry_Date AS TIMESTAMP)) AS Available_Until,
        NVL((SELECT SUM(C2.Claimed_Quantity) FROM Claims C2 WHERE C2.Food_ID = F.Food_ID AND C2.Status IN ('Approved','Completed')), 0) AS Approved_Qty,
        F.Quantity - NVL((SELECT SUM(C2.Claimed_Quantity) FROM Claims C2 WHERE C2.Food_ID = F.Food_ID AND C2.Status IN ('Approved','Completed')), 0) AS Remaining_Qty
        FROM Food_Listings F JOIN Providers P ON P.Provider_ID = F.Provider_ID
        ORDER BY F.Food_ID""")


def get_claims():
    return query("""SELECT C.Claim_ID, C.Food_ID, F.Food_Name,
        NVL(C.Claimed_Quantity, 0) AS Claimed_Qty,
        NVL((SELECT SUM(C2.Claimed_Quantity) FROM Claims C2 WHERE C2.Food_ID = F.Food_ID AND C2.Status IN ('Approved','Completed')), 0) AS Approved_Qty,
        F.Quantity - NVL((SELECT SUM(C2.Claimed_Quantity) FROM Claims C2 WHERE C2.Food_ID = F.Food_ID AND C2.Status IN ('Approved','Completed')), 0) AS Remaining_Qty,
        P.Name AS Provider_Name,
        R.Receiver_ID, R.Name AS Receiver_Name, R.Type AS Receiver_Type,
        R.City AS Receiver_City, R.Contact AS Receiver_Contact,
        C.Status, C.Timestamp AS Claim_Time
        FROM Claims C JOIN Food_Listings F ON F.Food_ID=C.Food_ID
        JOIN Providers P ON P.Provider_ID=F.Provider_ID
        JOIN Receivers R ON R.Receiver_ID=C.Receiver_ID
        ORDER BY C.Claim_ID DESC""")


def food_qty_info(food_id, exclude_claim_id=-1):
    """Total quantity of a listing and how much is already approved (Approved + Completed claims)."""
    df = query("""SELECT F.Quantity AS TOTAL_QTY,
        NVL((SELECT SUM(C.Claimed_Quantity) FROM Claims C
             WHERE C.Food_ID = F.Food_ID AND C.Status IN ('Approved','Completed')
               AND C.Claim_ID <> :ex), 0) AS APPROVED_QTY
        FROM Food_Listings F WHERE F.Food_ID = :fid""", {"fid": food_id, "ex": exclude_claim_id})
    total = float(df.iloc[0]["TOTAL_QTY"] or 0)
    approved = float(df.iloc[0]["APPROVED_QTY"] or 0)
    return total, approved


def safe_text(value):
    return "" if pd.isna(value) else str(value)


def as_date(value, fallback=None):
    if value is None or pd.isna(value):
        return fallback or date.today()
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return fallback or date.today()


def as_time(value, fallback):
    if value is None or pd.isna(value):
        return fallback
    if isinstance(value, datetime):
        return value.time().replace(microsecond=0)
    if isinstance(value, time):
        return value.replace(microsecond=0)
    return fallback

# Fail visibly rather than leaving an empty page if the connection or schema is wrong.
try:
    with get_conn().cursor() as cur:
        cur.execute("SELECT USER FROM DUAL")
        connected_user = cur.fetchone()[0]
    cols = query("SELECT COLUMN_NAME FROM USER_TAB_COLUMNS WHERE TABLE_NAME='FOOD_LISTINGS'")
    colnames = set(cols["COLUMN_NAME"].tolist())
    missing = {"AVAILABLE_FROM", "AVAILABLE_UNTIL"} - colnames
    if missing:
        st.error("The Oracle FOOD_LISTINGS table is missing required availability columns.")
        st.code("ALTER TABLE FOOD_LISTINGS ADD (" + ", ".join(f"{c} TIMESTAMP" for c in sorted(missing)) + ");")
        st.info("Run the SQL above once in SQL Developer using the same Oracle user as this app, then refresh.")
        st.stop()
    claim_cols = set(query("SELECT COLUMN_NAME FROM USER_TAB_COLUMNS WHERE TABLE_NAME='CLAIMS'")["COLUMN_NAME"].tolist())
    if "CLAIMED_QUANTITY" not in claim_cols:
        try:
            execute("ALTER TABLE Claims ADD (Claimed_Quantity NUMBER(10,2))")
        except Exception:
            st.error("The Oracle CLAIMS table needs a CLAIMED_QUANTITY column and the app could not add it.")
            st.code("ALTER TABLE CLAIMS ADD (CLAIMED_QUANTITY NUMBER(10,2));")
            st.info("Run the SQL above once in SQL Developer using the same Oracle user as this app, then refresh.")
            st.stop()
except Exception as err:
    st.error("Could not connect to Oracle or inspect the schema. Details are shown below.")
    st.exception(err)
    st.stop()

st.sidebar.caption(f"Connected to Oracle as {connected_user}")
page = st.sidebar.radio("Navigation", ["Explore Listings", "Contacts", "Claims & Status", "Manage Data", "Analytics"])

try:
    if page == "Explore Listings":
        df = get_listings()
        if df.empty:
            st.info("No food listings yet. Use Manage Data → Create to add a listing.")
        else:
            c1, c2, c3 = st.columns(3)
            c1.metric("Total listings", len(df))
            c2.metric("Total quantity", int(pd.to_numeric(df["QUANTITY"]).fillna(0).sum()))
            c3.metric("Providers", int(df["PROVIDER_NAME"].nunique()))
            f1, f2, f3 = st.columns(3)
            city_options = ["All"] + sorted(df["PROVIDER_CITY"].dropna().astype(str).unique().tolist())
            food_options = ["All"] + sorted(df["FOOD_TYPE"].dropna().astype(str).unique().tolist())
            meal_options = ["All"] + sorted(df["MEAL_TYPE"].dropna().astype(str).unique().tolist())
            city = f1.selectbox("City", city_options)
            food_type = f2.selectbox("Food type", food_options)
            meal_type = f3.selectbox("Meal type", meal_options)
            if city != "All": df = df[df["PROVIDER_CITY"] == city]
            if food_type != "All": df = df[df["FOOD_TYPE"] == food_type]
            if meal_type != "All": df = df[df["MEAL_TYPE"] == meal_type]
            view = df.copy()
            for col in ["AVAILABLE_FROM", "AVAILABLE_UNTIL"]:
                view[col] = pd.to_datetime(view[col], errors="coerce").dt.strftime("%Y-%m-%d %H:%M").fillna("Not set")
            view = view.rename(columns={"FOOD_ID":"Food ID", "FOOD_NAME":"Food name", "QUANTITY":"Quantity",
                "APPROVED_QTY":"Approved qty", "REMAINING_QTY":"Remaining qty",
                "PROVIDER_NAME":"Provider", "PROVIDER_CITY":"Provider city",
                "LOCATION":"Pickup location", "FOOD_TYPE":"Food type", "MEAL_TYPE":"Meal type",
                "AVAILABLE_FROM":"Available from", "AVAILABLE_UNTIL":"Available until (expiry)"})
            show_cols = ["Food ID", "Food name", "Quantity", "Approved qty", "Remaining qty", "Provider", "Provider city", "Pickup location", "Food type", "Meal type", "Available from", "Available until (expiry)"]
            st.dataframe(view[show_cols], width='stretch', hide_index=True)

    elif page == "Contacts":
        st.subheader("Contact directory")
        ptab, rtab = st.tabs(["Providers", "Receivers"])
        with ptab:
            pdf = get_providers()
            st.dataframe(pdf, width='stretch', hide_index=True)
            st.caption(f"{len(pdf)} providers registered. Add more under Manage Data → Create.")
        with rtab:
            rdf = get_receivers()
            st.dataframe(rdf, width='stretch', hide_index=True)
            st.caption(f"{len(rdf)} receivers registered. Add more under Manage Data → Create.")

    elif page == "Claims & Status":
        st.subheader("Create claims, view receiver details, and update claim status")
        foods = query("""SELECT F.Food_ID,F.Food_Name,P.Name AS Provider_Name,P.City,
            F.Quantity - NVL((SELECT SUM(C2.Claimed_Quantity) FROM Claims C2 WHERE C2.Food_ID = F.Food_ID AND C2.Status IN ('Approved','Completed')), 0) AS Remaining_Qty
            FROM Food_Listings F JOIN Providers P ON P.Provider_ID=F.Provider_ID ORDER BY F.Food_ID""")
        recs = get_receivers()
        create_tab, history_tab, status_tab = st.tabs(["Create claim", "Claim history / receiver details", "Update status"])
        with create_tab:
            if foods.empty or recs.empty:
                st.warning("Register at least one provider, food listing, and receiver before creating a claim.")
            else:
                food_opts = {f"{r['FOOD_NAME']} — {r['PROVIDER_NAME']} ({r['CITY']}, food ID {int(r['FOOD_ID'])}, remaining {float(r['REMAINING_QTY'] or 0):g})": int(r["FOOD_ID"]) for _, r in foods.iterrows()}
                receiver_opts = {f"{r['NAME']} — {r['CITY']} (receiver ID {int(r['RECEIVER_ID'])})": int(r["RECEIVER_ID"]) for _, r in recs.iterrows()}
                with st.form("create_claim_form", clear_on_submit=True):
                    chosen_food = st.selectbox("Food listing", list(food_opts))
                    chosen_receiver = st.selectbox("Receiver / NGO", list(receiver_opts))
                    claim_qty = st.number_input("Quantity to claim", min_value=0.01, value=1.0, step=1.0)
                    initial_status = st.selectbox("Initial status", ["Pending", "Approved", "Completed", "Cancelled"])
                    submit_claim = st.form_submit_button("Create claim")
                if submit_claim:
                    total_q, approved_q = food_qty_info(food_opts[chosen_food])
                    remaining_q = total_q - approved_q
                    if claim_qty > remaining_q:
                        st.error(f"Only {remaining_q:g} is remaining for this food listing (total {total_q:g}, approved {approved_q:g}).")
                    else:
                        cid = next_id("CLAIMS", "CLAIM_ID")
                        execute("INSERT INTO Claims (Claim_ID,Food_ID,Receiver_ID,Status,Timestamp,Claimed_Quantity) VALUES (:cid,:fid,:rid,:status,SYSDATE,:q)",
                                {"cid": cid, "fid": food_opts[chosen_food], "rid": receiver_opts[chosen_receiver], "status": initial_status, "q": claim_qty})
                        st.success(f"Claim created successfully. Claim ID: {cid}")
                        st.rerun()
        with history_tab:
            claims = get_claims()
            if claims.empty:
                st.info("No claims have been created yet.")
            else:
                status_filter = st.selectbox("Filter by status", ["All"] + sorted(claims["STATUS"].dropna().unique().tolist()))
                shown = claims if status_filter == "All" else claims[claims["STATUS"] == status_filter]
                st.dataframe(shown, width='stretch', hide_index=True)
        with status_tab:
            claims = get_claims()
            if claims.empty:
                st.info("Create a claim first, then update its status here.")
            else:
                claim_opts = {f"Claim {int(r['CLAIM_ID'])}: {r['FOOD_NAME']} → {r['RECEIVER_NAME']} [{r['STATUS']}]": int(r["CLAIM_ID"]) for _, r in claims.iterrows()}
                chosen_claim = st.selectbox("Select claim", list(claim_opts), key="status_claim_sel")
                crow = claims[claims["CLAIM_ID"] == claim_opts[chosen_claim]].iloc[0]
                status_list = ["Pending", "Approved", "Completed", "Cancelled"]
                cur_status = crow["STATUS"] if crow["STATUS"] in status_list else "Pending"
                with st.form("update_claim_status_form"):
                    new_status = st.selectbox("New status", status_list, index=status_list.index(cur_status))
                    new_qty = st.number_input("Claimed quantity", min_value=0.0, value=float(crow["CLAIMED_QTY"] or 0), step=1.0)
                    update_status = st.form_submit_button("Save status")
                if update_status:
                    ok = True
                    if new_status in ("Approved", "Completed"):
                        total_q, approved_q = food_qty_info(int(crow["FOOD_ID"]), exclude_claim_id=int(crow["CLAIM_ID"]))
                        if new_qty <= 0:
                            st.error("Enter a claimed quantity greater than 0 before approving.")
                            ok = False
                        elif approved_q + new_qty > total_q:
                            st.error(f"Only {total_q - approved_q:g} is remaining for this food listing (total {total_q:g}, already approved {approved_q:g}).")
                            ok = False
                    if ok:
                        execute("UPDATE Claims SET Status=:status, Claimed_Quantity=:q WHERE Claim_ID=:cid",
                                {"status": new_status, "q": new_qty, "cid": claim_opts[chosen_claim]})
                        st.success("Claim updated.")
                        st.rerun()

    elif page == "Manage Data":
        st.subheader("Create, update, and delete records")
        create_tab, update_tab, delete_tab = st.tabs(["Create / Insert", "Update / Edit", "Delete"])
        with create_tab:
            entity = st.selectbox("Record type to create", ["Provider", "Receiver", "Food listing"], key="create_entity")
            if entity == "Provider":
                with st.form("create_provider", clear_on_submit=True):
                    name = st.text_input("Provider name *")
                    typ = st.text_input("Provider type *", value="Restaurant")
                    address = st.text_input("Address")
                    city = st.text_input("City *")
                    contact = st.text_input("Contact")
                    submit = st.form_submit_button("Insert provider")
                if submit:
                    if not name.strip() or not typ.strip() or not city.strip(): st.error("Name, type, and city are required.")
                    else:
                        pid = next_id("PROVIDERS", "PROVIDER_ID")
                        execute("INSERT INTO Providers (Provider_ID,Name,Type,Address,City,Contact) VALUES (:id,:n,:t,:a,:c,:p)", {"id":pid,"n":name.strip(),"t":typ.strip(),"a":address.strip(),"c":city.strip(),"p":contact.strip()})
                        st.success(f"Provider inserted with ID {pid}."); st.rerun()
            elif entity == "Receiver":
                with st.form("create_receiver", clear_on_submit=True):
                    name = st.text_input("Receiver / NGO name *")
                    typ = st.text_input("Receiver type *", value="NGO")
                    city = st.text_input("City *")
                    contact = st.text_input("Contact")
                    submit = st.form_submit_button("Insert receiver")
                if submit:
                    if not name.strip() or not typ.strip() or not city.strip(): st.error("Name, type, and city are required.")
                    else:
                        rid = next_id("RECEIVERS", "RECEIVER_ID")
                        execute("INSERT INTO Receivers (Receiver_ID,Name,Type,City,Contact) VALUES (:id,:n,:t,:c,:p)", {"id":rid,"n":name.strip(),"t":typ.strip(),"c":city.strip(),"p":contact.strip()})
                        st.success(f"Receiver inserted with ID {rid}."); st.rerun()
            else:
                ps = get_providers()
                if ps.empty: st.warning("Create a provider first.")
                else:
                    provider_opts = {f"{r['NAME']} — {r['CITY']} (ID {int(r['PROVIDER_ID'])})": int(r["PROVIDER_ID"]) for _, r in ps.iterrows()}
                    with st.form("create_food_listing", clear_on_submit=True):
                        provider_label = st.selectbox("Provider", list(provider_opts))
                        food_name = st.text_input("Food name *")
                        quantity = st.number_input("Quantity", min_value=0.0, value=1.0, step=1.0)
                        food_type = st.text_input("Food type", value="Vegetarian")
                        meal_type = st.text_input("Meal type", value="Lunch")
                        location = st.text_input("Pickup location (blank uses provider city)")
                        af_date = st.date_input("Available from date", value=date.today())
                        af_time = st.time_input("Available from time", value=time(12, 0))
                        au_date = st.date_input("Available until date (expiry date)", value=date.today())
                        au_time = st.time_input("Available until time (expiry time)", value=time(14, 0))
                        submit = st.form_submit_button("Insert food listing")
                    if submit:
                        start_dt = datetime.combine(af_date, af_time); end_dt = datetime.combine(au_date, au_time)
                        exp_dt = end_dt  # expiry = available until
                        if not food_name.strip() or not food_type.strip() or not meal_type.strip(): st.error("Food name, food type, and meal type are required.")
                        elif end_dt <= start_dt: st.error("Available-until must be later than available-from.")
                        else:
                            pid = provider_opts[provider_label]
                            provider = ps[ps["PROVIDER_ID"] == pid].iloc[0]
                            fid = next_id("FOOD_LISTINGS", "FOOD_ID")
                            execute("""INSERT INTO Food_Listings (Food_ID,Food_Name,Quantity,Expiry_Date,Provider_ID,Provider_Type,Location,Food_Type,Meal_Type,Available_From,Available_Until)
                                VALUES (:id,:n,:q,:exp,:pid,:pt,:loc,:ft,:mt,:af,:au)""",
                                {"id":fid,"n":food_name.strip(),"q":quantity,"exp":exp_dt,"pid":pid,"pt":safe_text(provider["TYPE"]),"loc":location.strip() or safe_text(provider["CITY"]),"ft":food_type.strip(),"mt":meal_type.strip(),"af":start_dt,"au":end_dt})
                            st.success(f"Food listing inserted with ID {fid}."); st.rerun()
        with update_tab:
            entity = st.selectbox("Record type to update", ["Provider", "Receiver", "Food listing"], key="update_entity")
            if entity == "Provider":
                df = get_providers()
                if df.empty: st.info("No providers to update.")
                else:
                    opts = {f"{r['NAME']} (ID {int(r['PROVIDER_ID'])})": int(r['PROVIDER_ID']) for _, r in df.iterrows()}
                    chosen = st.selectbox("Choose provider", list(opts), key="upd_provider_sel")
                    row = df[df["PROVIDER_ID"] == opts[chosen]].iloc[0]
                    with st.form("update_provider"):
                        name = st.text_input("Provider name", safe_text(row["NAME"]))
                        typ = st.text_input("Provider type", safe_text(row["TYPE"]))
                        address = st.text_input("Address", safe_text(row["ADDRESS"]))
                        city = st.text_input("City", safe_text(row["CITY"]))
                        contact = st.text_input("Contact", safe_text(row["CONTACT"]))
                        submit = st.form_submit_button("Save provider changes")
                    if submit:
                        execute("UPDATE Providers SET Name=:n,Type=:t,Address=:a,City=:c,Contact=:p WHERE Provider_ID=:id", {"n":name.strip(),"t":typ.strip(),"a":address.strip(),"c":city.strip(),"p":contact.strip(),"id":opts[chosen]})
                        st.success("Provider updated."); st.rerun()
            elif entity == "Receiver":
                df = get_receivers()
                if df.empty: st.info("No receivers to update.")
                else:
                    opts = {f"{r['NAME']} (ID {int(r['RECEIVER_ID'])})": int(r['RECEIVER_ID']) for _, r in df.iterrows()}
                    chosen = st.selectbox("Choose receiver", list(opts), key="upd_receiver_sel")
                    row = df[df["RECEIVER_ID"] == opts[chosen]].iloc[0]
                    with st.form("update_receiver"):
                        name = st.text_input("Receiver name", safe_text(row["NAME"]))
                        typ = st.text_input("Receiver type", safe_text(row["TYPE"]))
                        city = st.text_input("City", safe_text(row["CITY"]))
                        contact = st.text_input("Contact", safe_text(row["CONTACT"]))
                        submit = st.form_submit_button("Save receiver changes")
                    if submit:
                        execute("UPDATE Receivers SET Name=:n,Type=:t,City=:c,Contact=:p WHERE Receiver_ID=:id", {"n":name.strip(),"t":typ.strip(),"c":city.strip(),"p":contact.strip(),"id":opts[chosen]})
                        st.success("Receiver updated."); st.rerun()
            else:
                df = get_listings(); ps = get_providers()
                if df.empty: st.info("No food listings to update.")
                else:
                    opts = {f"ID {int(r['FOOD_ID'])} — {r['FOOD_NAME']}": int(r['FOOD_ID']) for _, r in df.iterrows()}
                    chosen = st.selectbox("Choose food listing", list(opts), key="upd_food_sel")
                    row = df[df["FOOD_ID"] == opts[chosen]].iloc[0]
                    provider_opts = {f"{r['NAME']} — {r['CITY']} (ID {int(r['PROVIDER_ID'])})": int(r['PROVIDER_ID']) for _, r in ps.iterrows()}
                    provider_labels = list(provider_opts)
                    current_provider = next((label for label, pid in provider_opts.items() if pid == int(row["PROVIDER_ID"])), provider_labels[0])
                    afd = as_date(row["AVAILABLE_FROM"]); aft = as_time(row["AVAILABLE_FROM"], time(12,0))
                    # Older rows may have no AVAILABLE_UNTIL, so fall back to EXPIRY_DATE
                    aud = as_date(row["AVAILABLE_UNTIL"], as_date(row["EXPIRY_DATE"])); aut = as_time(row["AVAILABLE_UNTIL"], as_time(row["EXPIRY_DATE"], time(14,0)))
                    with st.form("update_food_listing"):
                        name = st.text_input("Food name", safe_text(row["FOOD_NAME"]))
                        qty = st.number_input("Quantity", min_value=0.0, value=float(row["QUANTITY"] or 0), step=1.0)
                        prov_label = st.selectbox("Provider", provider_labels, index=provider_labels.index(current_provider))
                        loc = st.text_input("Pickup location", safe_text(row["LOCATION"]))
                        ft = st.text_input("Food type", safe_text(row["FOOD_TYPE"]))
                        mt = st.text_input("Meal type", safe_text(row["MEAL_TYPE"]))
                        afd2 = st.date_input("Available from date", value=afd, key="uafd")
                        aft2 = st.time_input("Available from time", value=aft, key="uaft")
                        aud2 = st.date_input("Available until date (expiry date)", value=aud, key="uaud")
                        aut2 = st.time_input("Available until time (expiry time)", value=aut, key="uaut")
                        submit = st.form_submit_button("Save food listing changes")
                    if submit:
                        start_dt = datetime.combine(afd2, aft2); end_dt = datetime.combine(aud2, aut2)
                        exp_dt = end_dt  # expiry = available until
                        if not name.strip(): st.error("Food name is required.")
                        elif end_dt <= start_dt: st.error("Available-until must be later than available-from.")
                        else:
                            pid = provider_opts[prov_label]; prow = ps[ps["PROVIDER_ID"] == pid].iloc[0]
                            execute("""UPDATE Food_Listings SET Food_Name=:n,Quantity=:q,Provider_ID=:pid,Provider_Type=:pt,Location=:loc,Food_Type=:ft,Meal_Type=:mt,Expiry_Date=:exp,Available_From=:af,Available_Until=:au WHERE Food_ID=:id""",
                                {"n":name.strip(),"q":qty,"pid":pid,"pt":safe_text(prow["TYPE"]),"loc":loc.strip() or safe_text(prow["CITY"]),"ft":ft.strip(),"mt":mt.strip(),"exp":exp_dt,"af":start_dt,"au":end_dt,"id":opts[chosen]})
                            st.success("Food listing updated."); st.rerun()
        with delete_tab:
            entity = st.selectbox("Record type to delete", ["Food listing", "Provider", "Receiver", "Claim"], key="delete_entity")
            if entity == "Food listing":
                df = query("SELECT Food_ID, Food_Name FROM Food_Listings ORDER BY Food_ID")
                if df.empty: st.info("No food listings to delete.")
                else:
                    opts = {f"ID {int(r['FOOD_ID'])} — {r['FOOD_NAME']}": int(r['FOOD_ID']) for _, r in df.iterrows()}
                    chosen = st.selectbox("Choose food listing", list(opts), key="del_food_sel")
                    st.warning("A food listing with claims may not be deletable until those claims are removed.")
                    confirm = st.checkbox("Confirm permanent deletion", key="confirm_delete_food")
                    if st.button("Delete food listing"):
                        if not confirm: st.error("Tick the confirmation checkbox first.")
                        else:
                            safe_delete("DELETE FROM Food_Listings WHERE Food_ID=:id", {"id":opts[chosen]}, "Food listing deleted.", "Cannot delete this food listing because it has claims. Delete those claims first (Delete → Claim), then try again.")
            elif entity == "Provider":
                df = get_providers()
                if df.empty: st.info("No providers to delete.")
                else:
                    opts = {f"{r['NAME']} (ID {int(r['PROVIDER_ID'])})": int(r['PROVIDER_ID']) for _, r in df.iterrows()}
                    chosen = st.selectbox("Choose provider", list(opts), key="del_provider_sel")
                    st.warning("Oracle will prevent deletion if food listings reference this provider.")
                    confirm = st.checkbox("Confirm permanent deletion", key="confirm_delete_provider")
                    if st.button("Delete provider"):
                        if not confirm: st.error("Tick the confirmation checkbox first.")
                        else:
                            safe_delete("DELETE FROM Providers WHERE Provider_ID=:id", {"id":opts[chosen]}, "Provider deleted.", "Cannot delete this provider because it still has food listings. Delete those listings first (Delete → Food listing), then try again.")
            elif entity == "Receiver":
                df = get_receivers()
                if df.empty: st.info("No receivers to delete.")
                else:
                    opts = {f"{r['NAME']} (ID {int(r['RECEIVER_ID'])})": int(r['RECEIVER_ID']) for _, r in df.iterrows()}
                    chosen = st.selectbox("Choose receiver", list(opts), key="del_receiver_sel")
                    st.warning("Oracle will prevent deletion if claims reference this receiver.")
                    confirm = st.checkbox("Confirm permanent deletion", key="confirm_delete_receiver")
                    if st.button("Delete receiver"):
                        if not confirm: st.error("Tick the confirmation checkbox first.")
                        else:
                            safe_delete("DELETE FROM Receivers WHERE Receiver_ID=:id", {"id":opts[chosen]}, "Receiver deleted.", "Cannot delete this receiver because it has claims. Delete those claims first (Delete → Claim), then try again.")
            else:
                df = query("SELECT Claim_ID, Food_ID, Receiver_ID, Status FROM Claims ORDER BY Claim_ID")
                if df.empty: st.info("No claims to delete.")
                else:
                    opts = {f"Claim {int(r['CLAIM_ID'])} — food {int(r['FOOD_ID'])}, receiver {int(r['RECEIVER_ID'])} [{r['STATUS']} ]": int(r['CLAIM_ID']) for _, r in df.iterrows()}
                    chosen = st.selectbox("Choose claim", list(opts), key="del_claim_sel")
                    confirm = st.checkbox("Confirm permanent deletion", key="confirm_delete_claim")
                    if st.button("Delete claim"):
                        if not confirm: st.error("Tick the confirmation checkbox first.")
                        else:
                            execute("DELETE FROM Claims WHERE Claim_ID=:id", {"id":opts[chosen]}); st.success("Claim deleted."); st.rerun()

    elif page == "Analytics":
        st.subheader("Donation and claim analytics")
        p = get_providers(); r = get_receivers(); f = get_listings(); c = query("SELECT COUNT(*) AS N FROM Claims")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Providers", len(p)); m2.metric("Receivers", len(r)); m3.metric("Food listings", len(f)); m4.metric("Claims", int(c.iloc[0]["N"]))
        st.subheader("Claims by status")
        st.dataframe(query("SELECT Status, COUNT(*) AS Total FROM Claims GROUP BY Status ORDER BY Status"), width='stretch', hide_index=True)
        st.subheader("Food quantity by city")
        st.dataframe(query("""SELECT P.City, SUM(F.Quantity) AS Total_Quantity, COUNT(F.Food_ID) AS Listings
            FROM Food_Listings F JOIN Providers P ON P.Provider_ID=F.Provider_ID
            GROUP BY P.City ORDER BY Total_Quantity DESC"""), width='stretch', hide_index=True)

except Exception as err:
    st.error(f"Something failed on the '{page}' page. This is the actual error needed to fix it:")
    st.exception(err)
    st.info("Check the VS Code terminal too. No database records are deleted by displaying this error.")

st.sidebar.caption("Oracle database | Local development")