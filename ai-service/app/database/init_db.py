from app.database.migrations import initialize_database


def init_database():

    initialize_database()


if __name__ == "__main__":

    init_database()

    print("Database tables created")
