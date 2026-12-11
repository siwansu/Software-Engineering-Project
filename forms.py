"""WTForms classes. They give us CSRF protection and server-side validation."""
from datetime import date

from flask_wtf import FlaskForm
from wtforms import (DateField, DecimalField, PasswordField, SelectField,
                     StringField, SubmitField)
from wtforms.validators import (DataRequired, Email, EqualTo, Length,
                                NumberRange, Optional, ValidationError)

from config import PAYMENT_METHODS


def password_strength(form, field):
    """Passwords need at least one letter and one number."""
    text = field.data or ""
    has_letter = any(ch.isalpha() for ch in text)
    has_digit = any(ch.isdigit() for ch in text)
    if not (has_letter and has_digit):
        raise ValidationError("Password must contain at least one letter and one number.")


class RegisterForm(FlaskForm):
    name = StringField("Full name", validators=[DataRequired(), Length(max=100)])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=150)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=8, max=128), password_strength])
    confirm_password = PasswordField("Confirm password", validators=[
        DataRequired(), EqualTo("password", message="Passwords must match.")])
    submit = SubmitField("Create account")


class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Log in")


class ProfileForm(FlaskForm):
    name = StringField("Full name", validators=[DataRequired(), Length(max=100)])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=150)])
    submit = SubmitField("Save profile")


class ChangePasswordForm(FlaskForm):
    current_password = PasswordField("Current password", validators=[DataRequired()])
    new_password = PasswordField("New password", validators=[
        DataRequired(), Length(min=8, max=128), password_strength])
    confirm_password = PasswordField("Confirm new password", validators=[
        DataRequired(), EqualTo("new_password", message="Passwords must match.")])
    submit = SubmitField("Change password")


class TransactionForm(FlaskForm):
    type = SelectField("Type", choices=[("expense", "Expense"), ("income", "Income")])
    amount = DecimalField("Amount", places=2, validators=[
        DataRequired(), NumberRange(min=0.01, max=9999999999.99)])
    category_id = SelectField("Category", coerce=int, validators=[DataRequired()])
    transaction_date = DateField("Date", default=date.today, validators=[DataRequired()])
    payment_method = SelectField("Payment method", choices=[(m, m) for m in PAYMENT_METHODS])
    description = StringField("Description", validators=[Optional(), Length(max=255)])
    submit = SubmitField("Save transaction")
