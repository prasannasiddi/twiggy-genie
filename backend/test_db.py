from app.database import test_database_connection

if __name__ == "__main__":
    try:
        result = test_database_connection()

        if result == 1:
            print("SUCCESS: Connected to Neon PostgreSQL!")
        else:
            print("Unexpected database response:", result)

    except Exception as error:
        print("DATABASE CONNECTION FAILED")
        print(type(error).__name__)
        print(error)