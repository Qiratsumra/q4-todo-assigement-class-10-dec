from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from uuid import uuid4, UUID

app = FastAPI(title="Todo List API", version="1.0.0")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

# Pydantic Models
class TodoBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    completed: bool = False
    priority: Optional[str] = Field("medium", pattern="^(low|medium|high)$")

class TodoCreate(TodoBase):
    pass

class TodoUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    completed: Optional[bool] = None
    priority: Optional[str] = Field(None, pattern="^(low|medium|high)$")

class Todo(TodoBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# In-memory database
todos_db: dict[UUID, dict] = {}

# CRUD Operations
@app.get("/")
async def root():
    return {
        "message": "Todo List API",
        "endpoints": {
            "GET /todos": "Get all todos",
            "GET /todos/{id}": "Get a specific todo",
            "POST /todos": "Create a new todo",
            "PUT /todos/{id}": "Update a todo",
            "DELETE /todos/{id}": "Delete a todo"
        }
    }

@app.post("/todos", response_model=Todo, status_code=status.HTTP_201_CREATED)
async def create_todo(todo: TodoCreate):
    """Create a new todo item"""
    todo_id = uuid4()
    now = datetime.now()
    
    todo_data = {
        "id": todo_id,
        "title": todo.title,
        "description": todo.description,
        "completed": todo.completed,
        "priority": todo.priority,
        "created_at": now,
        "updated_at": now
    }
    
    todos_db[todo_id] = todo_data
    return todo_data

@app.get("/todos", response_model=List[Todo])
async def get_todos(
    completed: Optional[bool] = None,
    priority: Optional[str] = None
):
    """Get all todos with optional filters"""
    todos = list(todos_db.values())
    
    if completed is not None:
        todos = [t for t in todos if t["completed"] == completed]
    
    if priority is not None:
        todos = [t for t in todos if t["priority"] == priority]
    
    return sorted(todos, key=lambda x: x["created_at"], reverse=True)

@app.get("/todos/{todo_id}", response_model=Todo)
async def get_todo(todo_id: UUID):
    """Get a specific todo by ID"""
    if todo_id not in todos_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Todo with id {todo_id} not found"
        )
    return todos_db[todo_id]

@app.put("/todos/{todo_id}", response_model=Todo)
async def update_todo(todo_id: UUID, todo_update: TodoUpdate):
    """Update an existing todo"""
    if todo_id not in todos_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Todo with id {todo_id} not found"
        )
    
    todo_data = todos_db[todo_id]
    
    update_data = todo_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        todo_data[field] = value
    
    todo_data["updated_at"] = datetime.now()
    todos_db[todo_id] = todo_data
    
    return todo_data

@app.delete("/todos/{todo_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_todo(todo_id: UUID):
    """Delete a todo"""
    if todo_id not in todos_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Todo with id {todo_id} not found"
        )
    
    del todos_db[todo_id]
    return None

@app.delete("/todos", status_code=status.HTTP_204_NO_CONTENT)
async def delete_all_todos():
    """Delete all todos"""
    todos_db.clear()
    return None

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)