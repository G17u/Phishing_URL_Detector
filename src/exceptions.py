
# general
class InvalidURLError(ValueError):
    pass

# feature extraction exceptions
# the extra class is used because if the url is too long, this might be a sign of the url being a phishing url
class URLTooLongError(InvalidURLError):
    pass

# data exceptions
class JsonFilesErrorException(Exception):
    pass

# Model exceptions
class UnkownModelException(ValueError):
    pass

class InvalidParametersException(ValueError):
    pass

class ModelNotFoundException(Exception):
    pass

class InvalidActivationFunctionException(ValueError):
    pass

class ModelListIncorrectException(Exception):
    pass