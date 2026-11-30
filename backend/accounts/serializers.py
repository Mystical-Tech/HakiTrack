from django.contrib.auth.password_validation import validate_password
from django.core.validators import RegexValidator
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "email", "first_name", "last_name", "phone", "role"]


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    phone = serializers.CharField(
        validators=[RegexValidator(r"^254[17]\d{8}$", "Use the format 2547XXXXXXXX or 2541XXXXXXXX.")]
    )

    class Meta:
        model = User
        # "role" is deliberately missing: nobody can sign up as staff.
        fields = ["username", "email", "first_name", "last_name", "phone", "password"]

    def validate_email(self, value):
        value = value.lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value

    def validate(self, data):
        candidate = User(**{k: v for k, v in data.items() if k != "password"})
        try:
            validate_password(data["password"], candidate)
        except DjangoValidationError as error:
            raise serializers.ValidationError({"password": list(error.messages)})
        return data

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)  # hashes the password
