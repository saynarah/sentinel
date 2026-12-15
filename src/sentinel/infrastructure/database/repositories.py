from uuid import UUID

from sqlalchemy.orm import Session

from sentinel.infrastructure.database.models import Investigation


class InvestigationRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, investigation: Investigation) -> None:
        self.session.add(investigation)

    def get(
        self,
        investigation_id: UUID,
    ) -> Investigation | None:
        return self.session.get(
            Investigation,
            investigation_id,
        )
