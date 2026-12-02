from django.core.validators import RegexValidator

# One rule, used by the registration form AND Django admin.
phone_validator = RegexValidator(r"^254[17]\d{8}$", "Use the format 2547XXXXXXXX or 2541XXXXXXXX.")
