# Stack examples

## code-quality.md — Architecture: Clean Layered Structure

- Infrastructure MUST NOT leak into domain (no SQLAlchemy models in domain entities)

## code-quality.md — SOLID — Practical Application

- In Python: if using ABC or Protocol, implementations must honor the full contract.

## code-quality.md — Functions and Classes

- Dataclasses / Pydantic models for data containers. Classes with methods for behavior.

## code-quality.md — Error Handling

```python
# Wrong
try:
    result = db.execute(query)
except Exception:
    return None

# Correct
try:
    result = await self._session.execute(query)
except SQLAlchemyError as e:
    raise RepositoryError(f"Failed to fetch order {order_id}") from e
```

## code-quality.md — Repository Pattern — Required for All Data Access

```python
# domain/repositories/order_repository.py
from typing import Protocol
from uuid import UUID
from domain.entities.order import Order

class OrderRepository(Protocol):
    async def get_by_id(self, order_id: UUID) -> Order | None: ...
    async def save(self, order: Order) -> Order: ...
    async def delete(self, order_id: UUID) -> None: ...
```

## code-quality.md — Dependency Injection

```python
# application/use_cases/create_order.py
class CreateOrderUseCase:
    def __init__(
        self,
        order_repo: OrderRepository,
        event_publisher: EventPublisher,
        payment_service: PaymentService,
    ) -> None:
        self._order_repo = order_repo
        self._event_publisher = event_publisher
        self._payment_service = payment_service

    async def execute(self, command: CreateOrderCommand) -> Order:
        ...
```

## testing-standards.md — Philosophy: Test Behavior, Not Implementation

```python
# Wrong — tests implementation detail
def test_order_calls_repository_save():
    repo = Mock()
    use_case = CreateOrderUseCase(repo)
    use_case.execute(command)
    repo.save.assert_called_once()  # testing internals

# Correct — tests observable behavior
async def test_created_order_is_retrievable():
    repo = InMemoryOrderRepository()
    use_case = CreateOrderUseCase(repo)
    
    order = await use_case.execute(CreateOrderCommand(customer_id=uuid4(), items=[...]))
    
    saved = await repo.get_by_id(order.id)
    assert saved is not None
    assert saved.status == OrderStatus.PENDING
```

## testing-standards.md — Test Structure: AAA

```python
async def test_order_cannot_exceed_maximum_items():
    # Arrange
    repo = InMemoryOrderRepository()
    use_case = CreateOrderUseCase(repo, event_bus=FakeEventBus())
    command = CreateOrderCommand(
        customer_id=uuid4(),
        items=[OrderItemDTO(product_id=uuid4(), quantity=1)] * 51,  # over limit
    )

    # Act & Assert
    with pytest.raises(OrderValidationError, match="maximum 50 items"):
        await use_case.execute(command)
```

## testing-standards.md — InMemory Repositories — Required Pattern

```python
# tests/fakes/repositories.py
class InMemoryOrderRepository:
    def __init__(self) -> None:
        self._store: dict[UUID, Order] = {}

    async def get_by_id(self, order_id: UUID) -> Order | None:
        return self._store.get(order_id)

    async def save(self, order: Order) -> Order:
        self._store[order.id] = order
        return order

    async def delete(self, order_id: UUID) -> None:
        self._store.pop(order_id, None)

    # Test helpers — not part of the Protocol
    def all(self) -> list[Order]:
        return list(self._store.values())

    def count(self) -> int:
        return len(self._store)
```

## testing-standards.md — Test Naming

```python
# Wrong
def test_create_order():
def test_order_error():
def test_1():

# Correct
async def test_order_creation_publishes_order_created_event():
async def test_cancelled_order_cannot_be_shipped():
async def test_order_with_zero_quantity_item_raises_validation_error():
```

## testing-standards.md — Fixtures

```python
# conftest.py
import pytest
from tests.fakes.repositories import InMemoryOrderRepository
from tests.fakes.event_bus import FakeEventBus

@pytest.fixture
def order_repo() -> InMemoryOrderRepository:
    return InMemoryOrderRepository()

@pytest.fixture
def event_bus() -> FakeEventBus:
    return FakeEventBus()

@pytest.fixture
def create_order_use_case(order_repo, event_bus) -> CreateOrderUseCase:
    return CreateOrderUseCase(order_repo=order_repo, event_publisher=event_bus)

# Reusable domain object builders
@pytest.fixture
def valid_order_command() -> CreateOrderCommand:
    return CreateOrderCommand(
        customer_id=uuid4(),
        items=[OrderItemDTO(product_id=uuid4(), quantity=2)],
        delivery_address="123 Main St, City, Country",
    )
```

## testing-standards.md — Integration Test Pattern

```python
# tests/integration/test_order_repository.py
import pytest
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession

@pytest.fixture(scope="session")
async def db_engine():
    engine = create_async_engine("postgresql+asyncpg://test:test@localhost/test_db")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()

@pytest.fixture
async def session(db_engine):
    async with AsyncSession(db_engine) as session:
        yield session
        await session.rollback()  # always rollback after test

async def test_order_repository_saves_and_retrieves(session):
    repo = PostgresOrderRepository(session)
    order = Order(id=uuid4(), status=OrderStatus.PENDING, customer_id=uuid4())
    
    await repo.save(order)
    retrieved = await repo.get_by_id(order.id)
    
    assert retrieved is not None
    assert retrieved.id == order.id
    assert retrieved.status == order.status
```
