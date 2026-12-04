import os

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import declarative_base, scoped_session, sessionmaker

from . import config


def _default_sqlalchemy_url() -> str:
    # Use the existing SQLite DB file through SQLAlchemy.
    db_path = os.path.abspath(config.DATABASE_PATH)
    return f'sqlite+pysqlite:///{db_path}'


def get_engine() -> Engine:
    url = os.getenv('SQLALCHEMY_DATABASE_URL', _default_sqlalchemy_url())
    # `future=True` is the default in SQLAlchemy 2.x; explicit is clearer here.
    return create_engine(url, future=True)


engine = get_engine()

db_session = scoped_session(
    sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
        future=True,
    )
)

Base = declarative_base()
Base.query = db_session.query_property()


def init_db() -> None:
    # Import models so they register on Base.metadata before create_all.
    from .app.models import (
        absolute_led_power,  # noqa: F401
        acquisition,  # noqa: F401
        acquisition_image,  # noqa: F401
        aperture_value,  # noqa: F401
        artifact,  # noqa: F401
        camera_settings,  # noqa: F401
        iso_value,  # noqa: F401
        led_power_value,  # noqa: F401
        profile,  # noqa: F401
        relative_led_power_value,  # noqa: F401
        relative_shutter_speed_value,  # noqa: F401
        rig_configuration,  # noqa: F401
        scenario,  # noqa: F401
        shutter_speed_value,  # noqa: F401
        turntable_increment,  # noqa: F401
    )

    Base.metadata.create_all(bind=engine)

    from .seeds import run_seeds

    run_seeds(db_session)


def main() -> None:
    # Callable initializer, but minimal: ensure the data dir exists and create SQLAlchemy tables.
    os.makedirs(config.DATA_DIR, exist_ok=True)
    init_db()


if __name__ == '__main__':
    main()
