from app.repositories.task_repository import (
    TaskRepository
)

class TaskService:

    @staticmethod
    def can_manage_tasks(user):

        if not user:
            return False

        if user.get("rol") == "dueno":
            return True

        return bool(
            user.get(
                "permisos",
                {}
            ).get(
                "puede_configurar",
                0
            )
        )

    @staticmethod
    def get_tasks(
        status,
        search_text
    ):
        return TaskRepository.get_tasks(
            status,
            search_text
        )

    @staticmethod
    def get_by_id(
        task_id
    ):
        return TaskRepository.get_by_id(
            task_id
        )

    @staticmethod
    def resolve(
        task_id,
        username
    ):
        TaskRepository.resolve(
            task_id,
            username
        )

    @staticmethod
    def delete(
        user,
        task_id
    ):

        if not TaskService.can_manage_tasks(
            user
        ):
            raise PermissionError(
                "No posee permisos para eliminar tareas."
            )

        TaskRepository.delete(
            task_id
        )