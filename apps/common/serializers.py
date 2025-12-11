from rest_framework import serializers


class BaseSerializer(serializers.Serializer):
    def create(self, validated_data):
        pass  # No creation needed

    def update(self, instance, validated_data):
        pass  # No update needed
