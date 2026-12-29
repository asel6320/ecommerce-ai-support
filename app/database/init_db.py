
from app.database.connection import Base, engine

# Import all models
from app.database.models import (
    Customer,
    Order,
    SupportTicket,
    TicketMessage,
    ToolCallLog
)


def init_database():

    print("Creating database tables...")

    Base.metadata.create_all(bind=engine)

    print("Database tables created successfully!")


if __name__ == "__main__":
    init_database()
