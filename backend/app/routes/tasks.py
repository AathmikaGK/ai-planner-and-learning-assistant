"""
Tasks API Routes
Handles CRUD operations for tasks, dependencies, and priority management
"""
from fastapi import APIRouter, HTTPException
from app.services.database import supabase
from app.models.schemas import (
    TaskCreate,
    TaskUpdate,
    TaskResponse,
    TaskDependencyCreate
)
from typing import List, Optional
from datetime import datetime

router = APIRouter(prefix="/tasks", tags=["Tasks"])


@router.get("/{user_email}", response_model=List[TaskResponse])
async def get_user_tasks(
    user_email: str,
    status: Optional[str] = None,
    subject_id: Optional[str] = None
):
    """
    Get all tasks for a user, ranked by calculated_priority

    Query params:
    - status: Filter by status ('pending', 'in_progress', 'completed')
    - subject_id: Filter by user_subject_id
    """
    try:
        # Use the view that includes joined data
        query = supabase.table("tasks_with_details").select("*").eq(
            "user_email", user_email
        )

        if status:
            query = query.eq("status", status)

        if subject_id:
            query = query.eq("user_subject_id", subject_id)

        # Order by calculated_priority (desc) then due_date (asc)
        result = query.order(
            "calculated_priority", desc=True
        ).order(
            "due_date", desc=False, nullsfirst=False
        ).execute()

        return result.data if result.data else []

    except Exception as e:
        # If view doesn't exist, fallback to basic query
        print(f"View query failed, using fallback: {e}")
        try:
            query = supabase.table("tasks").select("*").eq(
                "user_email", user_email
            )

            if status:
                query = query.eq("status", status)

            if subject_id:
                query = query.eq("user_subject_id", subject_id)

            result = query.order(
                "calculated_priority", desc=True
            ).execute()

            return result.data if result.data else []

        except Exception as e2:
            raise HTTPException(status_code=500, detail=str(e2))


@router.post("/", response_model=dict)
async def create_task(task: TaskCreate):
    """Create a new task manually"""
    try:
        task_data = {
            "user_email": task.user_email,
            "title": task.title,
            "description": task.description,
            "due_date": task.due_date.isoformat() if task.due_date else None,
            "user_subject_id": task.user_subject_id,
            "material_id": task.material_id,
            "manual_priority": task.manual_priority,
            "deadline_confidence": task.deadline_confidence,
            "deadline_source": task.deadline_source,
            "extracted_text_snippet": task.extracted_text_snippet,
            "status": "pending"
        }

        result = supabase.table("tasks").insert(task_data).execute()

        if not result.data:
            raise HTTPException(status_code=500, detail="Failed to create task")

        return {
            "message": "Task created successfully",
            "task": result.data[0]
        }

    except HTTPException:
        raise
    except Exception as e:
        print(f"Error creating task: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/detail/{task_id}", response_model=TaskResponse)
async def get_task(task_id: str):
    """Get a single task by ID"""
    try:
        # Try view first
        result = supabase.table("tasks_with_details").select("*").eq(
            "id", task_id
        ).execute()

        if not result.data:
            # Fallback to basic table
            result = supabase.table("tasks").select("*").eq(
                "id", task_id
            ).execute()

        if not result.data:
            raise HTTPException(status_code=404, detail="Task not found")

        return result.data[0]

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/{task_id}", response_model=dict)
async def update_task(task_id: str, update: TaskUpdate):
    """Update a task"""
    try:
        # Build update data, excluding None values
        update_data = {}

        if update.title is not None:
            update_data["title"] = update.title
        if update.description is not None:
            update_data["description"] = update.description
        if update.due_date is not None:
            update_data["due_date"] = update.due_date.isoformat()
        if update.manual_priority is not None:
            update_data["manual_priority"] = update.manual_priority
        if update.status is not None:
            update_data["status"] = update.status
            # Set completed_at timestamp if marking as completed
            if update.status == "completed":
                update_data["completed_at"] = datetime.now().isoformat()
            elif update.status == "pending":
                update_data["completed_at"] = None
        if update.user_subject_id is not None:
            update_data["user_subject_id"] = update.user_subject_id

        if not update_data:
            raise HTTPException(status_code=400, detail="No fields to update")

        result = supabase.table("tasks").update(update_data).eq(
            "id", task_id
        ).execute()

        if not result.data:
            raise HTTPException(status_code=404, detail="Task not found")

        return {
            "message": "Task updated successfully",
            "task": result.data[0]
        }

    except HTTPException:
        raise
    except Exception as e:
        print(f"Error updating task: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{task_id}")
async def delete_task(task_id: str):
    """Delete a task"""
    try:
        # Delete dependencies first (both directions)
        supabase.table("task_dependencies").delete().eq(
            "task_id", task_id
        ).execute()
        supabase.table("task_dependencies").delete().eq(
            "depends_on_task_id", task_id
        ).execute()

        # Delete the task
        result = supabase.table("tasks").delete().eq("id", task_id).execute()

        if not result.data:
            raise HTTPException(status_code=404, detail="Task not found")

        return {"message": "Task deleted successfully"}

    except HTTPException:
        raise
    except Exception as e:
        print(f"Error deleting task: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{task_id}/complete")
async def complete_task(task_id: str):
    """Mark a task as completed"""
    try:
        result = supabase.table("tasks").update({
            "status": "completed",
            "completed_at": datetime.now().isoformat()
        }).eq("id", task_id).execute()

        if not result.data:
            raise HTTPException(status_code=404, detail="Task not found")

        return {
            "message": "Task marked as completed",
            "task": result.data[0]
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{task_id}/uncomplete")
async def uncomplete_task(task_id: str):
    """Mark a completed task as pending again"""
    try:
        result = supabase.table("tasks").update({
            "status": "pending",
            "completed_at": None
        }).eq("id", task_id).execute()

        if not result.data:
            raise HTTPException(status_code=404, detail="Task not found")

        return {
            "message": "Task marked as pending",
            "task": result.data[0]
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================
# DEPENDENCY MANAGEMENT
# ============================================

@router.post("/{task_id}/dependencies")
async def add_dependency(task_id: str, depends_on_task_id: str):
    """
    Add a dependency: task_id depends on depends_on_task_id
    (depends_on_task_id must be completed before task_id can start)
    """
    try:
        # Validate both tasks exist
        task = supabase.table("tasks").select("id").eq("id", task_id).execute()
        depends_on = supabase.table("tasks").select("id").eq(
            "id", depends_on_task_id
        ).execute()

        if not task.data:
            raise HTTPException(status_code=404, detail="Task not found")
        if not depends_on.data:
            raise HTTPException(
                status_code=404, detail="Dependency task not found"
            )

        # Check for circular dependency
        if await _would_create_cycle(task_id, depends_on_task_id):
            raise HTTPException(
                status_code=400,
                detail="This would create a circular dependency"
            )

        # Create dependency
        result = supabase.table("task_dependencies").insert({
            "task_id": task_id,
            "depends_on_task_id": depends_on_task_id
        }).execute()

        return {
            "message": "Dependency added successfully",
            "dependency": result.data[0] if result.data else None
        }

    except HTTPException:
        raise
    except Exception as e:
        if "duplicate key" in str(e).lower():
            raise HTTPException(
                status_code=400, detail="Dependency already exists"
            )
        print(f"Error adding dependency: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{task_id}/dependencies/{depends_on_task_id}")
async def remove_dependency(task_id: str, depends_on_task_id: str):
    """Remove a dependency"""
    try:
        result = supabase.table("task_dependencies").delete().eq(
            "task_id", task_id
        ).eq("depends_on_task_id", depends_on_task_id).execute()

        return {"message": "Dependency removed successfully"}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{task_id}/dependencies")
async def get_task_dependencies(task_id: str):
    """Get all dependencies for a task (both directions)"""
    try:
        # Tasks this task depends on
        depends_on = supabase.table("task_dependencies").select(
            "depends_on_task_id, tasks!task_dependencies_depends_on_task_id_fkey(id, title, status, due_date)"
        ).eq("task_id", task_id).execute()

        # Tasks that depend on this task
        blocked_by_this = supabase.table("task_dependencies").select(
            "task_id, tasks!task_dependencies_task_id_fkey(id, title, status, due_date)"
        ).eq("depends_on_task_id", task_id).execute()

        return {
            "depends_on": depends_on.data if depends_on.data else [],
            "blocks": blocked_by_this.data if blocked_by_this.data else []
        }

    except Exception as e:
        # Fallback without joins if foreign key issues
        print(f"Dependency query with joins failed: {e}")
        try:
            depends_on = supabase.table("task_dependencies").select(
                "depends_on_task_id"
            ).eq("task_id", task_id).execute()

            blocked_by_this = supabase.table("task_dependencies").select(
                "task_id"
            ).eq("depends_on_task_id", task_id).execute()

            return {
                "depends_on": depends_on.data if depends_on.data else [],
                "blocks": blocked_by_this.data if blocked_by_this.data else []
            }
        except Exception as e2:
            raise HTTPException(status_code=500, detail=str(e2))


# ============================================
# BULK OPERATIONS
# ============================================

@router.post("/recalculate-priorities/{user_email}")
async def recalculate_all_priorities(user_email: str):
    """
    Trigger recalculation of all task priorities for a user
    Useful after bulk updates or dependency changes
    """
    try:
        # Get all pending tasks
        tasks = supabase.table("tasks").select("id").eq(
            "user_email", user_email
        ).neq("status", "completed").execute()

        if not tasks.data:
            return {"message": "No tasks to recalculate", "count": 0}

        # Touch each task to trigger the update trigger
        count = 0
        for task in tasks.data:
            supabase.table("tasks").update({
                "updated_at": datetime.now().isoformat()
            }).eq("id", task["id"]).execute()
            count += 1

        return {
            "message": f"Recalculated priorities for {count} tasks",
            "count": count
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================
# HELPER FUNCTIONS
# ============================================

async def _would_create_cycle(task_id: str, new_dependency_id: str) -> bool:
    """
    Check if adding this dependency would create a circular reference
    Uses BFS to traverse dependency graph
    """
    try:
        visited = set()
        queue = [new_dependency_id]

        while queue:
            current = queue.pop(0)
            if current == task_id:
                return True  # Found a cycle

            if current in visited:
                continue
            visited.add(current)

            # Get what current depends on
            deps = supabase.table("task_dependencies").select(
                "depends_on_task_id"
            ).eq("task_id", current).execute()

            if deps.data:
                for dep in deps.data:
                    queue.append(dep["depends_on_task_id"])

        return False

    except Exception as e:
        print(f"Cycle check error: {e}")
        return False  # Allow on error, let DB constraints handle it
