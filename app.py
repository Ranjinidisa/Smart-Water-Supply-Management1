
import streamlit as st
import pandas as pd
from datetime import date, time
from db import fetch_all, fetch_one, execute, notify
from auth import authenticate, hash_password, create_initial_admin


# --------------------------------------------------
# 1. PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Smart Water Supply Management",
    page_icon="💧",
    layout="wide"
)


# --------------------------------------------------
# 2. INITIAL DATABASE SETUP
# --------------------------------------------------

@st.cache_resource
def initialise():
    create_initial_admin()
    return True


try:
    initialise()
except Exception as e:
    st.error("MySQL connection failed.")
    st.error("Please check MySQL server and db.py settings.")
    st.code(str(e))
    st.stop()


# --------------------------------------------------
# 3. COMMON FUNCTIONS
# --------------------------------------------------

def logout():
    keys = [
        "user_id",
        "username",
        "full_name",
        "role",
        "area_id"
    ]

    for key in keys:
        st.session_state.pop(key, None)

    st.rerun()


def send_notification(user_id, message):
    if user_id:
        notify(user_id, message)


def get_admins():
    return fetch_all("""
        SELECT user_id
        FROM users
        WHERE role='admin' AND is_active=1
    """)


def notify_all_admins(message):
    for admin in get_admins():
        send_notification(admin["user_id"], message)


def show_bell():

    uid = st.session_state.user_id

    result = fetch_one("""
        SELECT COUNT(*) AS total
        FROM notifications
        WHERE user_id=%s AND is_read=0
    """, (uid,))

    count = result["total"] if result else 0

    with st.popover(f"🔔 Notifications ({count})"):

        rows = fetch_all("""
            SELECT notification_id, message, is_read, created_at
            FROM notifications
            WHERE user_id=%s
            ORDER BY created_at DESC
            LIMIT 30
        """, (uid,))

        if not rows:
            st.info("No notifications yet.")

        for item in rows:

            if item["is_read"]:
                st.write("⚪ " + item["message"])
            else:
                st.write("🟠 **" + item["message"] + "**")

            st.caption(str(item["created_at"]))

            if not item["is_read"]:

                if st.button(
                    "Mark as read",
                    key=f"read_{item['notification_id']}"
                ):

                    execute("""
                        UPDATE notifications
                        SET is_read=1
                        WHERE notification_id=%s
                        AND user_id=%s
                    """, (item["notification_id"], uid))

                    st.rerun()

        if count > 0:

            if st.button("Mark all as read"):

                execute("""
                    UPDATE notifications
                    SET is_read=1
                    WHERE user_id=%s
                """, (uid,))

                st.rerun()


# --------------------------------------------------
# 4. LOGIN AND RESIDENT REGISTRATION
# --------------------------------------------------

def login_screen():

    st.title("💧 Smart Local Water Supply Monitoring")
    st.caption("Complaint Management System")

    left, right = st.columns(2)

    # ---------------- LOGIN ----------------

    with left:

        st.subheader("🔐 Login")

        with st.form("login_form"):

            username = st.text_input("Username")

            password = st.text_input(
                "Password",
                type="password"
            )

            login = st.form_submit_button(
                "Login",
                use_container_width=True
            )

        if login:

            if not username.strip() or not password:
                st.error("Enter username and password.")

            else:

                user = authenticate(
                    username.strip(),
                    password
                )

                if user:

                    for key in [
                        "user_id",
                        "username",
                        "full_name",
                        "role",
                        "area_id"
                    ]:
                        st.session_state[key] = user[key]

                    st.rerun()

                else:
                    st.error("Invalid username or password.")

    # ---------------- REGISTRATION ----------------

    with right:

        st.subheader("📝 Resident Registration")

        areas = fetch_all("""
            SELECT area_id, area_name, city, pincode
            FROM areas
            WHERE is_active=1
            ORDER BY area_name
        """)

        if not areas:

            st.warning(
                "Admin must add an active area before residents can register."
            )

        else:

            area_map = {
                f"{a['area_name']} - {a['city']} ({a['pincode'] or 'No PIN'})":
                a["area_id"]
                for a in areas
            }

            with st.form("resident_register"):

                full_name = st.text_input("Full Name")

                username = st.text_input("Create Username")

                email = st.text_input("Email")

                phone = st.text_input("Mobile Number")

                address = st.text_input(
                    "Door Number / Street Address"
                )

                landmark = st.text_input(
                    "Nearby Landmark"
                )

                selected_area = st.selectbox(
                    "Select Your Area",
                    list(area_map.keys())
                )

                password = st.text_input(
                    "Password (minimum 8 characters)",
                    type="password"
                )

                confirm_password = st.text_input(
                    "Confirm Password",
                    type="password"
                )

                register = st.form_submit_button(
                    "Register as Resident",
                    use_container_width=True
                )

            if register:

                if not all([
                    full_name.strip(),
                    username.strip(),
                    email.strip(),
                    password,
                    address.strip()
                ]):

                    st.error("Please fill all required fields.")

                elif len(password) < 8:

                    st.error("Password must contain at least 8 characters.")

                elif password != confirm_password:

                    st.error("Passwords do not match.")

                else:

                    try:

                        execute("""
                            INSERT INTO users
                            (
                                username,
                                full_name,
                                email,
                                password_hash,
                                phone,
                                role,
                                area_id,
                                address_line,
                                landmark
                            )
                            VALUES (%s,%s,%s,%s,%s,'resident',%s,%s,%s)
                        """, (
                            username.strip(),
                            full_name.strip(),
                            email.strip(),
                            hash_password(password),
                            phone.strip() or None,
                            area_map[selected_area],
                            address.strip(),
                            landmark.strip() or None
                        ))

                        st.success(
                            "Registration successful! You can now log in."
                        )

                    except Exception as e:

                        st.error(
                            "Registration failed. Username or email may already exist."
                        )

                        st.caption(str(e))


# --------------------------------------------------
# 5. RESIDENT DASHBOARD
# --------------------------------------------------

def resident_dashboard():

    uid = st.session_state.user_id
    area_id = st.session_state.area_id

    st.title("🏠 Resident Dashboard")

    tabs = st.tabs([
        "Overview",
        "Water Schedule",
        "Submit Complaint",
        "Track Complaints",
        "Feedback",
        "My Profile"
    ])

    # ---------------- OVERVIEW ----------------

    with tabs[0]:

        a, b, c = st.columns(3)

        a.metric(
            "My Complaints",
            fetch_one("""
                SELECT COUNT(*) n
                FROM complaints
                WHERE resident_id=%s
            """, (uid,))["n"]
        )

        b.metric(
            "Pending / Active",
            fetch_one("""
                SELECT COUNT(*) n
                FROM complaints
                WHERE resident_id=%s
                AND status IN ('pending','assigned','in_progress')
            """, (uid,))["n"]
        )

        c.metric(
            "Completed",
            fetch_one("""
                SELECT COUNT(*) n
                FROM complaints
                WHERE resident_id=%s
                AND status='completed'
            """, (uid,))["n"]
        )

        area = fetch_one("""
            SELECT area_name, city, pincode
            FROM areas
            WHERE area_id=%s
        """, (area_id,))

        if area:

            st.info(
                f"Your Area: {area['area_name']}, "
                f"{area['city']} - {area['pincode'] or ''}"
            )

    # ---------------- WATER SCHEDULE ----------------

    with tabs[1]:

        st.subheader("My Area Water Supply Schedule")

        rows = fetch_all("""
            SELECT supply_date, start_time, end_time, status, notes
            FROM water_schedules
            WHERE area_id=%s
            ORDER BY supply_date DESC
        """, (area_id,))

        if rows:
            st.dataframe(
                pd.DataFrame(rows),
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("No water supply schedules available.")

    # ---------------- SUBMIT COMPLAINT ----------------

    with tabs[2]:

        st.subheader("Register Water Complaint")

        with st.form("complaint_form"):

            complaint_type = st.selectbox(
                "Complaint Type",
                [
                    "Water Leakage",
                    "Low Water Pressure",
                    "Dirty Water",
                    "Delayed Water Supply",
                    "Unexpected Water Shortage",
                    "Other"
                ]
            )

            description = st.text_area(
                "Describe Your Problem"
            )

            priority = st.selectbox(
                "Priority",
                ["low", "medium", "high"],
                index=1
            )

            submit = st.form_submit_button(
                "Submit Complaint"
            )

        if submit:

            if not description.strip():

                st.error("Please describe your problem.")

            else:

                try:

                    complaint_id = execute("""
                        INSERT INTO complaints
                        (
                            resident_id,
                            area_id,
                            complaint_type,
                            description,
                            priority
                        )
                        VALUES (%s,%s,%s,%s,%s)
                    """, (
                        uid,
                        area_id,
                        complaint_type,
                        description.strip(),
                        priority
                    ))

                    notify_all_admins(
                        f"New complaint #{complaint_id} received: {complaint_type}"
                    )

                    st.success(
                        f"Complaint #{complaint_id} submitted successfully."
                    )

                except Exception as e:

                    st.error("Unable to submit complaint.")
                    st.code(str(e))

    # ---------------- TRACK COMPLAINTS ----------------

    
    with tabs[3]:

        st.subheader("Track My Complaints")

        rows = fetch_all("""
            SELECT
                c.complaint_id,
                c.complaint_type,
                c.description,
                c.priority,
                c.status,
                c.created_at,
                w.full_name AS assigned_worker
            FROM complaints c

            LEFT JOIN (
                SELECT
                    complaint_id,
                    MAX(assignment_id) AS latest_assignment_id
                FROM worker_assignments
                GROUP BY complaint_id
            ) latest_wa
                ON latest_wa.complaint_id = c.complaint_id

            LEFT JOIN worker_assignments wa
                ON wa.assignment_id = latest_wa.latest_assignment_id

            LEFT JOIN users w
                ON w.user_id = wa.worker_id

            WHERE c.resident_id = %s
            ORDER BY c.created_at DESC
        """, (uid,))

        if rows:
            st.dataframe(
                pd.DataFrame(rows),
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("You have not submitted any complaints yet.")


    # ---------------- FEEDBACK ----------------

    with tabs[4]:

        st.subheader("Rate Completed Complaints")

        rows = fetch_all("""
            SELECT c.complaint_id, c.complaint_type
            FROM complaints c

            LEFT JOIN feedback f
                ON f.complaint_id=c.complaint_id
                AND f.user_id=c.resident_id

            WHERE c.resident_id=%s
            AND c.status='completed'
            AND f.feedback_id IS NULL
        """, (uid,))

        if rows:

            choices = {
                f"Complaint #{r['complaint_id']} - {r['complaint_type']}":
                r["complaint_id"]
                for r in rows
            }

            with st.form("feedback_form"):

                selected = st.selectbox(
                    "Select Complaint",
                    list(choices.keys())
                )

                rating = st.slider(
                    "Rate Service",
                    1,
                    5,
                    5
                )

                comments = st.text_area("Your Feedback")

                submit = st.form_submit_button(
                    "Submit Feedback"
                )

            if submit:

                cid = choices[selected]

                try:

                    execute("""
                        INSERT INTO feedback
                        (complaint_id,user_id,rating,comments)
                        VALUES (%s,%s,%s,%s)
                    """, (
                        cid,
                        uid,
                        rating,
                        comments.strip()
                    ))

                    notify_all_admins(
                        f"New {rating}-star feedback received for complaint #{cid}."
                    )

                    st.success("Feedback submitted successfully.")

                except Exception as e:

                    st.error("Unable to save feedback.")
                    st.code(str(e))

        else:

            st.info(
                "No completed complaints are waiting for feedback."
            )

    # ---------------- MY PROFILE ----------------

    with tabs[5]:

        profile = fetch_one("""
            SELECT
                u.full_name,
                u.username,
                u.email,
                u.phone,
                u.address_line,
                u.landmark,
                a.area_name,
                a.city,
                a.pincode
            FROM users u
            LEFT JOIN areas a ON a.area_id=u.area_id
            WHERE u.user_id=%s
        """, (uid,))

        if profile:
            st.write("**Name:**", profile["full_name"])
            st.write("**Username:**", profile["username"])
            st.write("**Email:**", profile["email"])
            st.write("**Phone:**", profile["phone"])
            st.write("**Address:**", profile["address_line"])
            st.write("**Landmark:**", profile["landmark"])
            st.write("**Area:**", profile["area_name"])
            st.write("**City:**", profile["city"])
            st.write("**Pincode:**", profile["pincode"])


# --------------------------------------------------
# 6. ADMIN DASHBOARD
# --------------------------------------------------

def admin_dashboard():

    admin_id = st.session_state.user_id

    st.title("👨‍💼 Admin Dashboard")

    tabs = st.tabs([
        "Overview",
        "Areas",
        "Workers",
        "Schedules",
        "Complaints & Assign",
        "Feedback",
        "Reports",
        "Residents"
    ])

    # ---------------- OVERVIEW ----------------

    with tabs[0]:

        cols = st.columns(4)

        metrics = [
            (
                "Residents",
                "SELECT COUNT(*) n FROM users WHERE role='resident'"
            ),
            (
                "Workers",
                "SELECT COUNT(*) n FROM users WHERE role='worker'"
            ),
            (
                "Complaints",
                "SELECT COUNT(*) n FROM complaints"
            ),
            (
                "Pending",
                "SELECT COUNT(*) n FROM complaints WHERE status='pending'"
            )
        ]

        for col, (label, sql) in zip(cols, metrics):

            result = fetch_one(sql)

            col.metric(label, result["n"])

    # ---------------- AREAS ----------------

    with tabs[1]:

        st.subheader("➕ Create New Area")

        with st.form("area_add"):

            name = st.text_input("Area Name")

            city = st.text_input("City", "Chennai")

            pincode = st.text_input("Pincode")

            ward = st.text_input("Ward Name")

            street = st.text_input("Street Name")

            landmark = st.text_input("Landmark")

            save = st.form_submit_button("Add Area")

        if save:

            if not name.strip() or not city.strip():

                st.error("Area name and city are required.")

            else:

                try:

                    execute("""
                        INSERT INTO areas
                        (
                            area_name,
                            city,
                            pincode,
                            ward_name,
                            street_name,
                            landmark,
                            is_active
                        )
                        VALUES (%s,%s,%s,%s,%s,%s,TRUE)
                    """, (
                        name.strip(),
                        city.strip(),
                        pincode.strip() or None,
                        ward.strip() or None,
                        street.strip() or None,
                        landmark.strip() or None
                    ))

                    st.success(
                        f"{name} area created successfully."
                    )

                    st.rerun()

                except Exception as e:

                    st.error("Unable to create area.")
                    st.code(str(e))

        st.divider()

        st.subheader("Manage Existing Areas")

        areas = fetch_all("""
            SELECT *
            FROM areas
            ORDER BY area_name
        """)

        if areas:

            st.dataframe(
                pd.DataFrame(areas),
                use_container_width=True,
                hide_index=True
            )

            area_map = {
                f"{a['area_name']} - {a['city']} (ID: {a['area_id']})":
                a
                for a in areas
            }

            with st.form("area_status_form"):

                selected_area = st.selectbox(
                    "Select Area",
                    list(area_map.keys())
                )

                active = st.selectbox(
                    "Area Registration Status",
                    ["Active", "Inactive"]
                )

                update = st.form_submit_button(
                    "Update Area Status"
                )

            if update:

                area = area_map[selected_area]

                execute("""
                    UPDATE areas
                    SET is_active=%s
                    WHERE area_id=%s
                """, (
                    1 if active == "Active" else 0,
                    area["area_id"]
                ))

                st.success("Area status updated.")
                st.rerun()

        else:

            st.info("No areas created yet.")

    # ---------------- WORKERS ----------------

    with tabs[2]:

        st.subheader("Create Worker Account")

        areas = fetch_all("""
            SELECT area_id, area_name
            FROM areas
            WHERE is_active=1
            ORDER BY area_name
        """)

        if areas:

            area_map = {
                a["area_name"]: a["area_id"]
                for a in areas
            }

            with st.form("worker_add"):

                name = st.text_input("Worker Full Name")

                username = st.text_input("Worker Username")

                email = st.text_input("Worker Email")

                phone = st.text_input("Worker Phone")

                area = st.selectbox(
                    "Worker Area",
                    list(area_map.keys())
                )

                password = st.text_input(
                    "Temporary Password",
                    type="password"
                )

                save = st.form_submit_button(
                    "Create Worker"
                )

            if save:

                if not all([
                    name.strip(),
                    username.strip(),
                    email.strip(),
                    password
                ]):

                    st.error("Please fill all required fields.")

                elif len(password) < 8:

                    st.error("Password must contain 8 characters.")

                else:

                    try:

                        execute("""
                            INSERT INTO users
                            (
                                username,
                                full_name,
                                email,
                                password_hash,
                                phone,
                                role,
                                area_id
                            )
                            VALUES (%s,%s,%s,%s,%s,'worker',%s)
                        """, (
                            username.strip(),
                            name.strip(),
                            email.strip(),
                            hash_password(password),
                            phone.strip() or None,
                            area_map[area]
                        ))

                        st.success("Worker account created.")

                    except Exception as e:

                        st.error("Unable to create worker.")
                        st.code(str(e))

        else:

            st.warning("Admin must create an active area first.")

        workers = fetch_all("""
            SELECT
                u.user_id,
                u.full_name,
                u.username,
                u.email,
                u.phone,
                a.area_name
            FROM users u
            LEFT JOIN areas a ON a.area_id=u.area_id
            WHERE u.role='worker'
            ORDER BY u.full_name
        """)

        st.subheader("Worker List")

        st.dataframe(
            pd.DataFrame(workers),
            use_container_width=True,
            hide_index=True
        )

    # ---------------- SCHEDULES ----------------

    with tabs[3]:

        st.subheader("Update Water Supply Schedule")

        areas = fetch_all("""
            SELECT area_id, area_name
            FROM areas
            WHERE is_active=1
            ORDER BY area_name
        """)

        if areas:

            area_map = {
                a["area_name"]: a["area_id"]
                for a in areas
            }

            with st.form("schedule_add"):

                area = st.selectbox(
                    "Select Area",
                    list(area_map.keys())
                )

                supply_date = st.date_input(
                    "Supply Date",
                    date.today()
                )

                start = st.time_input(
                    "Start Time",
                    time(6, 0)
                )

                end = st.time_input(
                    "End Time",
                    time(8, 0)
                )

                notes = st.text_input("Notes")

                save = st.form_submit_button(
                    "Save Schedule"
                )

            if save:

                if end <= start:

                    st.error("End time must be later than start time.")

                else:

                    try:

                        selected_area_id = area_map[area]

                        execute("""
                            INSERT INTO water_schedules
                            (
                                area_id,
                                supply_date,
                                start_time,
                                end_time,
                                notes,
                                created_by
                            )
                            VALUES (%s,%s,%s,%s,%s,%s)
                        """, (
                            selected_area_id,
                            supply_date,
                            start,
                            end,
                            notes,
                            admin_id
                        ))

                        residents = fetch_all("""
                            SELECT user_id
                            FROM users
                            WHERE role='resident'
                            AND area_id=%s
                            AND is_active=1
                        """, (selected_area_id,))

                        for resident in residents:

                            send_notification(
                                resident["user_id"],
                                f"Water schedule updated for {area} on {supply_date}."
                            )

                        st.success(
                            "Schedule saved. Area residents notified."
                        )

                    except Exception as e:

                        st.error("Unable to save schedule.")
                        st.code(str(e))

        else:

            st.info("Create an active area first.")

        schedules = fetch_all("""
            SELECT
                s.schedule_id,
                a.area_name,
                s.supply_date,
                s.start_time,
                s.end_time,
                s.status,
                s.notes
            FROM water_schedules s
            JOIN areas a ON a.area_id=s.area_id
            ORDER BY s.supply_date DESC
        """)

        st.dataframe(
            pd.DataFrame(schedules),
            use_container_width=True,
            hide_index=True
        )

    # ---------------- COMPLAINTS & ASSIGN ----------------

    with tabs[4]:

        st.subheader("All Resident Complaints")

        complaints = fetch_all("""
            SELECT
                c.complaint_id,
                c.complaint_type,
                c.description,
                c.priority,
                c.status,
                c.created_at,
                r.full_name AS resident,
                r.phone,
                a.area_name
            FROM complaints c
            JOIN users r ON r.user_id=c.resident_id
            JOIN areas a ON a.area_id=c.area_id
            ORDER BY c.created_at DESC
        """)

        st.dataframe(
            pd.DataFrame(complaints),
            use_container_width=True,
            hide_index=True
        )

        open_complaints = fetch_all("""
            SELECT complaint_id, complaint_type, status
            FROM complaints
            WHERE status IN ('pending','assigned','in_progress')
            ORDER BY complaint_id DESC
        """)

        workers = fetch_all("""
            SELECT user_id, full_name
            FROM users
            WHERE role='worker'
            AND is_active=1
            ORDER BY full_name
        """)

        if open_complaints and workers:

            complaint_map = {
                f"#{c['complaint_id']} - {c['complaint_type']} ({c['status']})":
                c["complaint_id"]
                for c in open_complaints
            }

            worker_map = {
                w["full_name"]: w["user_id"]
                for w in workers
            }

            with st.form("assign_form"):

                complaint = st.selectbox(
                    "Select Complaint",
                    list(complaint_map.keys())
                )

                worker = st.selectbox(
                    "Assign Worker",
                    list(worker_map.keys())
                )

                assign = st.form_submit_button(
                    "Assign Worker"
                )

            if assign:

                cid = complaint_map[complaint]
                wid = worker_map[worker]

                try:

                    execute("""
                        INSERT INTO worker_assignments
                        (complaint_id,worker_id,assigned_by)
                        VALUES (%s,%s,%s)
                    """, (
                        cid,
                        wid,
                        admin_id
                    ))

                    execute("""
                        UPDATE complaints
                        SET status='assigned'
                        WHERE complaint_id=%s
                    """, (cid,))

                    resident = fetch_one("""
                        SELECT resident_id
                        FROM complaints
                        WHERE complaint_id=%s
                    """, (cid,))

                    send_notification(
                        wid,
                        f"Admin assigned complaint #{cid} to you."
                    )

                    send_notification(
                        resident["resident_id"],
                        f"Your complaint #{cid} has been assigned to {worker}."
                    )

                    st.success(
                        "Worker assigned. Both worker and resident notified."
                    )

                    st.rerun()

                except Exception as e:

                    st.error("Assignment failed.")
                    st.code(str(e))

        elif not workers:

            st.info("Create a worker account before assigning complaints.")

        else:

            st.info("No open complaints available.")

    # ---------------- FEEDBACK ----------------

    with tabs[5]:

        st.subheader("Resident Feedback")

        rows = fetch_all("""
            SELECT
                f.feedback_id,
                f.complaint_id,
                u.full_name AS resident,
                f.rating,
                f.comments,
                f.created_at
            FROM feedback f
            JOIN users u ON u.user_id=f.user_id
            ORDER BY f.created_at DESC
        """)

        st.dataframe(
            pd.DataFrame(rows),
            use_container_width=True,
            hide_index=True
        )

        avg = fetch_one("""
            SELECT AVG(rating) AS avg_rating
            FROM feedback
        """)["avg_rating"]

        if avg is not None:

            st.metric(
                "Average Rating",
                f"{float(avg):.1f}/5"
            )

        else:

            st.info("No feedback received yet.")

    # ---------------- REPORTS ----------------

    with tabs[6]:

        st.subheader("Area-wise Complaint Reports")

        rows = fetch_all("""
            SELECT
                a.area_name,
                COUNT(c.complaint_id) AS total_complaints,
                SUM(c.status='pending') AS pending,
                SUM(c.status='completed') AS completed
            FROM areas a
            LEFT JOIN complaints c
                ON c.area_id=a.area_id
            GROUP BY a.area_id,a.area_name
            ORDER BY total_complaints DESC
        """)

        if rows:

            st.dataframe(
                pd.DataFrame(rows),
                use_container_width=True,
                hide_index=True
            )

            chart_data = pd.DataFrame(rows).set_index("area_name")

            st.bar_chart(
                chart_data["total_complaints"]
            )

        else:

            st.info("No report data available.")

    # ---------------- RESIDENTS ----------------

    with tabs[7]:

        st.subheader("Registered Residents")

        residents = fetch_all("""
            SELECT
                u.user_id,
                u.full_name,
                u.username,
                u.email,
                u.phone,
                u.address_line,
                u.landmark,
                a.area_name,
                a.city,
                a.pincode,
                u.created_at
            FROM users u
            LEFT JOIN areas a ON a.area_id=u.area_id
            WHERE u.role='resident'
            ORDER BY u.created_at DESC
        """)

        st.dataframe(
            pd.DataFrame(residents),
            use_container_width=True,
            hide_index=True
        )


# --------------------------------------------------
# 7. WORKER DASHBOARD
# --------------------------------------------------

def worker_dashboard():

    uid = st.session_state.user_id

    st.title("🔧 Worker Dashboard")

    rows = fetch_all("""
        SELECT
            wa.assignment_id,
            wa.complaint_id,
            wa.assignment_status,
            c.complaint_type,
            c.description,
            c.priority,
            c.status,
            a.area_name,
            r.full_name AS resident,
            r.phone AS resident_phone,
            r.address_line,
            r.landmark
        FROM worker_assignments wa
        JOIN complaints c
            ON c.complaint_id=wa.complaint_id
        JOIN areas a
            ON a.area_id=c.area_id
        JOIN users r
            ON r.user_id=c.resident_id
        WHERE wa.worker_id=%s
        AND wa.assignment_status!='cancelled'
        ORDER BY wa.assigned_at DESC
    """, (uid,))

    st.subheader("My Assigned Complaints")

    st.dataframe(
        pd.DataFrame(rows),
        use_container_width=True,
        hide_index=True
    )

    if rows:

        available = {
            f"Assignment {r['assignment_id']} / "
            f"Complaint {r['complaint_id']} - {r['complaint_type']}":
            r
            for r in rows
            if r["assignment_status"] != "completed"
        }

        if available:

            with st.form("work_update"):

                selected = st.selectbox(
                    "Select Assigned Work",
                    list(available.keys())
                )

                status = st.selectbox(
                    "Work Status",
                    ["in_progress", "completed"]
                )

                note = st.text_input(
                    "Work Update Note"
                )

                save = st.form_submit_button(
                    "Update Work Status"
                )

            if save:

                item = available[selected]

                cid = item["complaint_id"]

                try:

                    execute("""
                        UPDATE worker_assignments
                        SET assignment_status=%s
                        WHERE assignment_id=%s
                        AND worker_id=%s
                    """, (
                        status,
                        item["assignment_id"],
                        uid
                    ))

                    execute("""
                        UPDATE complaints
                        SET status=%s
                        WHERE complaint_id=%s
                    """, (
                        status,
                        cid
                    ))

                    resident = fetch_one("""
                        SELECT resident_id
                        FROM complaints
                        WHERE complaint_id=%s
                    """, (cid,))

                    message = (
                        f"Complaint #{cid} status updated to "
                        f"{status.replace('_',' ')}."
                    )

                    if note.strip():
                        message += " " + note.strip()

                    send_notification(
                        resident["resident_id"],
                        message
                    )

                    st.success(
                        "Work status updated. Resident notified."
                    )

                    st.rerun()

                except Exception as e:

                    st.error("Unable to update work status.")
                    st.code(str(e))

        else:

            st.success("All your assigned tasks are completed.")

    else:

        st.info("No complaints assigned to you yet.")


# --------------------------------------------------
# 8. MAIN APPLICATION
# --------------------------------------------------

if "user_id" not in st.session_state:

    login_screen()

else:

    with st.sidebar:

        st.title("💧 Water Supply")

        st.write(
            f"Welcome, **{st.session_state.full_name}**"
        )

        st.caption(
            f"Role: {st.session_state.role.title()}"
        )

        show_bell()

        st.divider()

        if st.button(
            "Logout",
            use_container_width=True
        ):
            logout()

    if st.session_state.role == "admin":

        admin_dashboard()

    elif st.session_state.role == "resident":

        resident_dashboard()

    elif st.session_state.role == "worker":

        worker_dashboard()

    else:

        st.error("Unknown user role.")
