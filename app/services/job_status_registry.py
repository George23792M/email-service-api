"""Thread-safe process-local registry for template generation status."""

from collections import OrderedDict
from threading import RLock
from uuid import UUID

from app.core.exceptions import TemplateJobNotFoundError

MAX_JOB_STATUSES = 1000


class JobStatusRegistry:
    """Store a bounded snapshot of process-local template job status."""

    def __init__(self, max_entries: int = MAX_JOB_STATUSES) -> None:
        """Initialize an empty bounded registry."""
        if max_entries < 1:
            raise ValueError("max_entries must be positive")
        self._max_entries = max_entries
        self._jobs: OrderedDict[str, dict[str, str]] = OrderedDict()
        self._lock = RLock()

    def register_accepted(self, job_id: str, template_name: str) -> None:
        """Register a newly accepted job and then evict an older job if needed."""
        self._validate_job_id(job_id)
        with self._lock:
            self._jobs[job_id] = {
                "template_name": template_name,
                "status": "accepted",
            }
            self._evict_oldest()

    def mark_processing(self, job_id: str) -> None:
        """Move a known accepted job into processing."""
        with self._lock:
            job = self._known_job(job_id)
            job["status"] = "processing"

    def mark_completed(
        self,
        job_id: str,
        template_name: str,
        subject: str,
        body: str,
    ) -> None:
        """Store completed output only after successful persistence."""
        with self._lock:
            self._known_job(job_id)
            self._jobs[job_id] = {
                "template_name": template_name,
                "status": "completed",
                "subject": subject,
                "body": body,
            }

    def mark_failed(self, job_id: str, template_name: str) -> None:
        """Mark a job failed without retaining generated content or errors."""
        with self._lock:
            self._known_job(job_id)
            self._jobs[job_id] = {
                "template_name": template_name,
                "status": "failed",
            }

    def lookup(self, job_id: str) -> dict[str, str]:
        """Return a copied allowlisted status snapshot for a known job."""
        self._validate_job_id(job_id)
        with self._lock:
            job = self._known_job(job_id)
            return dict(job)

    def _known_job(self, job_id: str) -> dict[str, str]:
        """Return a job or hide malformed and unknown IDs as not found."""
        self._validate_job_id(job_id)
        job = self._jobs.get(job_id)
        if job is None:
            raise TemplateJobNotFoundError()
        self._jobs.move_to_end(job_id)
        return job

    def _evict_oldest(self) -> None:
        """Evict the least-recently-used job when the bound is exceeded."""
        while len(self._jobs) > self._max_entries:
            self._jobs.popitem(last=False)

    @staticmethod
    def _validate_job_id(job_id: str) -> None:
        """Reject malformed opaque identifiers with the stable not-found contract."""
        try:
            UUID(job_id)
        except (TypeError, ValueError, AttributeError) as error:
            raise TemplateJobNotFoundError() from error


job_status_registry = JobStatusRegistry()
