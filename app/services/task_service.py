from app.repositories.task_repository import (
    TaskRepository
)


class TaskService:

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
        task_id
    ):
        TaskRepository.delete(
            task_id
        )