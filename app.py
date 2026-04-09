from flask import Flask, render_template, request, redirect, url_for, flash
from models import db, User, Group, Membership, Expense, ExpenseShare
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from mincashflow import min_cash_flow

app = Flask(__name__)
app.secret_key = "supersecret"

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///splitwise.db"
db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "home"


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# ----------- ROUTES -----------

@app.route("/")
def home():
    return render_template("login.html")


@app.route("/register", methods=["POST"])
def register():
    username = request.form["username"]
    password = request.form["password"]

    existing = User.query.filter_by(username=username).first()
    if existing:
        flash("Username already taken")
        return redirect(url_for("register_page"))

    user = User(username=username, password=password)
    db.session.add(user)
    db.session.commit()

    return redirect("/")


@app.route("/register_page")
def register_page():
    return render_template("register.html")


@app.route("/login", methods=["POST"])
def login():
    username = request.form["username"]
    password = request.form["password"]

    user = User.query.filter_by(username=username, password=password).first()

    if user:
        login_user(user)
        return redirect("/dashboard")

    return "Invalid Credentials"


@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect("/")


@app.route("/dashboard")
@login_required
def dashboard():
    # Get user's groups
    memberships = Membership.query.filter_by(user_id=current_user.id).all()
    groups = []
    for m in memberships:
        group = Group.query.get(m.group_id)
        if group:
            groups.append(group)

    # Compute balances across all groups
    total_owe = 0
    total_owed = 0

    for group in groups:
        expenses = Expense.query.filter_by(group_id=group.id).all()
        for expense in expenses:
            if expense.settled:
                continue
            shares = ExpenseShare.query.filter_by(expense_id=expense.id).all()
            for share in shares:
                if share.user_id == current_user.id:
                    if expense.paid_by != current_user.id:
                        total_owe += share.share_amount
                    # If current user paid, others owe them
            if expense.paid_by == current_user.id:
                for share in shares:
                    if share.user_id != current_user.id:
                        total_owed += share.share_amount

    net_balance = total_owed - total_owe

    return render_template(
        "dashboard.html",
        groups=groups,
        total_owe=round(total_owe, 2),
        total_owed=round(total_owed, 2),
        net_balance=round(net_balance, 2)
    )


@app.route("/groups")
@login_required
def groups():
    memberships = Membership.query.filter_by(user_id=current_user.id).all()
    user_groups = []
    for m in memberships:
        group = Group.query.get(m.group_id)
        if group:
            member_count = Membership.query.filter_by(group_id=group.id).count()
            user_groups.append({"group": group, "member_count": member_count})
    return render_template("groups.html", user_groups=user_groups)


@app.route("/create_group", methods=["POST"])
@login_required
def create_group():
    name = request.form["group_name"]
    group = Group(name=name)
    db.session.add(group)
    db.session.commit()

    membership = Membership(user_id=current_user.id, group_id=group.id)
    db.session.add(membership)
    db.session.commit()

    return redirect(f"/group/{group.id}")


@app.route("/join_group", methods=["POST"])
@login_required
def join_group():
    passcode = request.form["passcode"]
    group = Group.query.filter_by(passcode=passcode).first()

    if group:
        existing = Membership.query.filter_by(user_id=current_user.id, group_id=group.id).first()
        if not existing:
            membership = Membership(user_id=current_user.id, group_id=group.id)
            db.session.add(membership)
            db.session.commit()
        return redirect(f"/group/{group.id}")

    flash("Invalid Passcode")
    return redirect(url_for("groups"))


@app.route("/group/<int:group_id>")
@login_required
def group_page(group_id):
    group = Group.query.get(group_id)
    if not group:
        return redirect(url_for("dashboard"))

    expenses = Expense.query.filter_by(group_id=group_id).all()

    memberships = Membership.query.filter_by(group_id=group_id).all()
    members = []
    for m in memberships:
        user = User.query.get(m.user_id)
        if user:
            members.append(user)

    # Prepare expense data with payer username
    expense_data = []
    total_expenses = 0

    for expense in expenses:
        payer = User.query.get(expense.paid_by)
        shares = ExpenseShare.query.filter_by(expense_id=expense.id).all()
        share_data = []
        for s in shares:
            share_user = User.query.get(s.user_id)
            share_data.append({
                "username": share_user.username if share_user else "Unknown",
                "amount": s.share_amount
            })

        expense_data.append({
            "id": expense.id,
            "title": expense.title,
            "amount": expense.amount,
            "paid_by": payer.username if payer else "Unknown",
            "paid_by_id": expense.paid_by,
            "settled": expense.settled,
            "group_id": group_id,
            "shares": share_data
        })
        total_expenses += expense.amount

    # Compute balances for current user in this group
    you_owe = 0
    you_are_owed = 0

    for expense in expenses:
        if expense.settled:
            continue
        shares = ExpenseShare.query.filter_by(expense_id=expense.id).all()
        for share in shares:
            if share.user_id == current_user.id and expense.paid_by != current_user.id:
                you_owe += share.share_amount
        if expense.paid_by == current_user.id:
            for share in shares:
                if share.user_id != current_user.id:
                    you_are_owed += share.share_amount

    return render_template(
        "group.html",
        group=group,
        expenses=expense_data,
        members=members,
        total_expenses=round(total_expenses, 2),
        you_owe=round(you_owe, 2),
        you_are_owed=round(you_are_owed, 2),
        current_user_id=current_user.id
    )


@app.route("/add_expense/<int:group_id>", methods=["POST"])
@login_required
def add_expense(group_id):
    title = request.form["title"]
    amount = float(request.form["amount"])
    paid_by = int(request.form["paid_by"])
    split_type = request.form["split_type"]

    expense = Expense(
        title=title,
        amount=amount,
        paid_by=paid_by,
        group_id=group_id
    )
    db.session.add(expense)
    db.session.commit()

    memberships = Membership.query.filter_by(group_id=group_id).all()
    member_ids = [m.user_id for m in memberships]

    if split_type == "equal":
        split_amount = amount / len(member_ids)
        for user_id in member_ids:
            share = ExpenseShare(
                expense_id=expense.id,
                user_id=user_id,
                share_amount=split_amount
            )
            db.session.add(share)

    elif split_type == "custom":
        for user_id in member_ids:
            custom_value = request.form.get(f"custom_{user_id}")
            if custom_value:
                share = ExpenseShare(
                    expense_id=expense.id,
                    user_id=user_id,
                    share_amount=float(custom_value)
                )
                db.session.add(share)

    db.session.commit()
    return redirect(f"/group/{group_id}")


# ----------- SIMPLIFY PAYMENTS -----------

@app.route("/simplify/<int:group_id>")
@login_required
def simplify(group_id):
    group = Group.query.get(group_id)
    if not group:
        return redirect(url_for("dashboard"))

    memberships = Membership.query.filter_by(group_id=group_id).all()
    member_ids = [m.user_id for m in memberships]

    balances = {user_id: 0 for user_id in member_ids}
    expenses = Expense.query.filter_by(group_id=group_id).all()

    for expense in expenses:
        if expense.settled:
            continue
        if expense.paid_by not in balances:
            balances[expense.paid_by] = 0
        balances[expense.paid_by] += expense.amount
        shares = ExpenseShare.query.filter_by(expense_id=expense.id).all()
        for share in shares:
            if share.user_id not in balances:
                balances[share.user_id] = 0
            balances[share.user_id] -= share.share_amount

    transactions = min_cash_flow(balances.copy())

    final_transactions = []
    for t in transactions:
        from_user = User.query.get(t["from"])
        to_user = User.query.get(t["to"])
        final_transactions.append({
            "from": from_user.username if from_user else "Unknown",
            "to": to_user.username if to_user else "Unknown",
            "amount": round(t["amount"], 2)
        })

    return render_template(
        "simplify.html",
        transactions=final_transactions,
        group=group
    )


@app.route("/settle_expense/<int:expense_id>", methods=["POST"])
@login_required
def settle_expense(expense_id):
    expense = Expense.query.get(expense_id)
    if not expense:
        flash("Expense not found")
        return redirect(url_for("dashboard"))
    expense.settled = not expense.settled
    db.session.commit()
    return redirect(f"/group/{expense.group_id}")


@app.route("/settings")
@login_required
def settings():
    return render_template("settings.html")


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)