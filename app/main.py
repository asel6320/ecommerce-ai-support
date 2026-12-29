from contextlib import asynccontextmanager
from fastapi import FastAPI

from app.routers.orders import router as orders_router
from app.routers.support import router as support_router
from app.routers.demo import router as demo_router
from app.routers.operator import router as operator_router
from app.services.ai_model import get_support_model


def create_app(model=None):
    @asynccontextmanager
    async def lifespan(application):
        application.state.model = model if model is not None else get_support_model()
        yield

    app = FastAPI(title="E-commerce AI Customer Support Manager", version="2.0.0", lifespan=lifespan)

    @app.get("/")
    def home():
        return {"message": "E-commerce AI Support API is running!"}

    @app.get("/health")
    def health():
        return {"status": "healthy", "model_loaded": True,
                "adapter": getattr(app.state.model, "adapter_id", "test model"),
                "device": str(getattr(app.state.model, "device", "test"))}

    app.include_router(orders_router)
    app.include_router(support_router)
    app.include_router(demo_router)
    app.include_router(operator_router)
    return app


app = create_app()
