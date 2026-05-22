"""Review state machine for managing review status transitions."""

from enum import Enum
from typing import Dict, List, Optional, Set


class ReviewStatus(Enum):
    """Review status enumeration."""
    PENDING = "pending"
    IN_REVIEW = "in_review"
    ADOPTED = "adopted"
    REJECTED = "rejected"


class InvalidTransitionError(Exception):
    """Raised when an invalid state transition is attempted."""
    pass


class ReviewStateMachine:
    """State machine for managing review session status transitions.

    Valid transitions:
    - PENDING -> IN_REVIEW (when reviewer starts reviewing)
    - IN_REVIEW -> ADOPTED (when review is accepted)
    - IN_REVIEW -> REJECTED (when review is rejected)
    - IN_REVIEW -> PENDING (when reviewer releases the review)
    - ADOPTED -> PENDING (when a new review cycle starts)
    - REJECTED -> PENDING (when a new review cycle starts)
    """

    VALID_TRANSITIONS: Dict[ReviewStatus, Set[ReviewStatus]] = {
        ReviewStatus.PENDING: {ReviewStatus.IN_REVIEW},
        ReviewStatus.IN_REVIEW: {
            ReviewStatus.ADOPTED,
            ReviewStatus.REJECTED,
            ReviewStatus.PENDING,
        },
        ReviewStatus.ADOPTED: {ReviewStatus.PENDING},
        ReviewStatus.REJECTED: {ReviewStatus.PENDING},
    }

    def __init__(self, initial_status: ReviewStatus = ReviewStatus.PENDING):
        """Initialize the state machine.

        Args:
            initial_status: The initial status, defaults to PENDING.
        """
        self._current_status = initial_status
        self._transition_history: List[ReviewStatus] = [initial_status]

    @property
    def current_status(self) -> ReviewStatus:
        """Get the current status."""
        return self._current_status

    @property
    def transition_history(self) -> List[ReviewStatus]:
        """Get the history of status transitions."""
        return self._transition_history.copy()

    def can_transition(self, target_status: ReviewStatus) -> bool:
        """Check if transition to target status is valid.

        Args:
            target_status: The target status to transition to.

        Returns:
            True if the transition is valid, False otherwise.
        """
        if self._current_status == target_status:
            return True
        valid_targets = self.VALID_TRANSITIONS.get(self._current_status, set())
        return target_status in valid_targets

    def transition(self, target_status: ReviewStatus) -> None:
        """Transition to a new status.

        Args:
            target_status: The target status to transition to.

        Raises:
            InvalidTransitionError: If the transition is not valid.
        """
        if self._current_status == target_status:
            return

        if not self.can_transition(target_status):
            raise InvalidTransitionError(
                f"Invalid transition from {self._current_status.value} "
                f"to {target_status.value}"
            )

        self._current_status = target_status
        self._transition_history.append(target_status)

    def get_available_transitions(self) -> List[ReviewStatus]:
        """Get list of available transitions from current status.

        Returns:
            List of valid target statuses from current status.
        """
        if self._current_status == ReviewStatus.ADOPTED:
            return [ReviewStatus.PENDING]
        if self._current_status == ReviewStatus.REJECTED:
            return [ReviewStatus.PENDING]
        if self._current_status == ReviewStatus.PENDING:
            return [ReviewStatus.IN_REVIEW]
        if self._current_status == ReviewStatus.IN_REVIEW:
            return [
                ReviewStatus.ADOPTED,
                ReviewStatus.REJECTED,
                ReviewStatus.PENDING,
            ]
        return []

    def is_terminal(self) -> bool:
        """Check if current status is a terminal state."""
        return self._current_status in {ReviewStatus.ADOPTED, ReviewStatus.REJECTED}

    def reset(self) -> None:
        """Reset the state machine to initial PENDING state."""
        self._current_status = ReviewStatus.PENDING
        self._transition_history = [ReviewStatus.PENDING]


def create_state_machine(
    initial_status: Optional[ReviewStatus] = None,
) -> ReviewStateMachine:
    """Factory function to create a new state machine.

    Args:
        initial_status: Optional initial status. Defaults to PENDING.

    Returns:
        A new ReviewStateMachine instance.
    """
    if initial_status is None:
        initial_status = ReviewStatus.PENDING
    return ReviewStateMachine(initial_status=initial_status)