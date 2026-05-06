from fastapi import APIRouter

from ..evals.golden_runner import run_golden_evaluation

router = APIRouter()


@router.get("/goldens")
def evaluate_goldens() -> dict:
    return run_golden_evaluation()


@router.post("/run")
def run_evaluations() -> dict:
    return run_golden_evaluation(write_report=True)
