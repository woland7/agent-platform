from app.jobs.repository import JobsRepository


class JobsService:
    def __init__(self) -> None:
        self._repository = JobsRepository()

    async def get_job(self, job_id: str):
        return await self._repository.get_job(job_id)
