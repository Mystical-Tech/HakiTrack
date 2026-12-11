from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import User
from .validators import phone_validator


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "email", "first_name", "last_name", "phone", "role"]


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    phone = serializers.CharField(validators=[phone_validator])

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


class StaffCreateSerializer(RegisterSerializer):
    """Used only by officers. Only these two roles may be created this way."""

    role = serializers.ChoiceField(choices=[
        (User.Role.INVESTIGATOR, "Investigator"),
        (User.Role.TRIBUNAL, "Tribunal Member"),
    ])

    class Meta(RegisterSerializer.Meta):
        fields = RegisterSerializer.Meta.fields + ["role"]


STAFF_ROLES = [User.Role.INVESTIGATOR, User.Role.TRIBUNAL]


class StaffSerializer(serializers.ModelSerializer):
    """List and edit staff. Username and role can never be changed here."""

    password = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name", "email", "phone", "role", "is_active", "password"]
        read_only_fields = ["id", "username", "role"]

    def validate_email(self, value):
        value = value.lower()
        if User.objects.filter(email__iexact=value).exclude(pk=self.instance.pk).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value

    def validate(self, data):
        password = data.get("password")
        if password:
            try:
                validate_password(password, self.instance)
            except DjangoValidationError as error:
                raise serializers.ValidationError({"password": list(error.messages)})
        return data

    def update(self, user, validated_data):
        password = validated_data.pop("password", "")
        for field, value in validated_data.items():
            setattr(user, field, value)
        if password:
            user.set_password(password)
        user.save()
        return user
