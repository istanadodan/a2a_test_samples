import logging

logging_format = "[%(asctime)s] %(name)s [%(lineno)d] - %(levelname)s %(message)s"
date_format = "%Y-%m-%d %H:%M:%S"


def setup_logger(log_level: int = logging.INFO):
    logging.basicConfig(format=logging_format, datefmt=date_format, level=log_level)
    return logging.getLogger("root")
