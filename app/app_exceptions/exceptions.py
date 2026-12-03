class UserNotFoundError(Exception): ...


class UserAlreadyExistsError(Exception): ...


class InvalidUUIDError(Exception): ...


class ProjectAlreadyExistsError(Exception): ...


class ProjectNotFoundError(Exception): ...


class RabbitMQServiceUnavailableError(Exception): ...


class FailedToUploadS3FileError(Exception): ...


class FiledToDeleteS3FileError(Exception): ...


class BaseImageValidationError(Exception): ...


class ImageFetchError(BaseImageValidationError): ...


class ImageFormatError(BaseImageValidationError): ...


class ImageSizeError(BaseImageValidationError): ...


class AuthBaseError(Exception): ...


class UnknownBotAuthError(AuthBaseError): ...


class UnsupportedClientTypeError(AuthBaseError): ...


class InvalidSignatureError(AuthBaseError): ...


class InvalidPayloadError(AuthBaseError): ...


class UserUnavailableError(Exception): ...


class CredentialAlreadyExistsError(Exception): ...


class InvalidCurrentPasswordError(Exception): ...


class PasswordChangeConflictError(Exception): ...


class EmailNotConfirmedError(Exception):
    def __init__(
        self,
        user_id: int,
    ) -> None:
        super().__init__("Email not confirmed")
        self.user_id = user_id
