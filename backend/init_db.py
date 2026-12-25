from app.database import engine
from app.models.models import Base

def initialize_database():
    print("Creating Twiggy Genie database tables...")

    Base.metadata.create_all(bind=engine)

    print("SUCCESS: Database tables created!")

    print("\nTables:")
    for table_name in Base.metadata.tables:
        print("-", table_name)


if __name__ == "__main__":
    initialize_database()