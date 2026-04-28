import json
import time

from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.db.models import Count, Exists, OuterRef, Prefetch, Q
from django.test.utils import CaptureQueriesContext

from users.models import Question, ReviewRequest, ScoringFeedback, StudentAnswer, Teacher


def _mine_final_feedback_exists_subquery(teacher_id: int):
    return ScoringFeedback.objects.filter(
        AnswerID=OuterRef("pk"),
        TeacherID_id=teacher_id,
        IsFinal=True,
    )


def _run_naive(question, teacher):
    mine_sq = _mine_final_feedback_exists_subquery(teacher.TeacherID)
    answers = (
        StudentAnswer.objects.filter(QuestionID=question)
        .select_related("StudentID")
        .annotate(_aic=Count("answer_images"), i_mine_published=Exists(mine_sq))
    )

    rows = []
    for answer in answers:
        has_feedback = ScoringFeedback.objects.filter(AnswerID=answer, IsFinal=True).exists()
        latest_feedback = (
            ScoringFeedback.objects.filter(AnswerID=answer).order_by("-CreatedAt").first()
        )
        final_feedback = (
            ScoringFeedback.objects.filter(AnswerID=answer, IsFinal=True)
            .order_by("-CreatedAt")
            .first()
        )
        final_feedback_count = ScoringFeedback.objects.filter(
            AnswerID=answer, IsFinal=True
        ).count()
        latest_review = (
            ReviewRequest.objects.filter(AnswerID=answer).order_by("-CreatedAt").first()
        )
        rows.append(
            (
                answer.AnswerID,
                has_feedback,
                latest_feedback.FeedbackID if latest_feedback else None,
                final_feedback.FeedbackID if final_feedback else None,
                final_feedback_count,
                latest_review.ReviewID if latest_review else None,
            )
        )
    return rows


def _run_optimized(question, teacher):
    mine_sq = _mine_final_feedback_exists_subquery(teacher.TeacherID)
    answers = (
        StudentAnswer.objects.filter(QuestionID=question)
        .select_related("StudentID")
        .annotate(
            _aic=Count("answer_images"),
            i_mine_published=Exists(mine_sq),
            final_feedback_count=Count(
                "feedbacks", filter=Q(feedbacks__IsFinal=True), distinct=True
            ),
        )
        .prefetch_related(
            Prefetch(
                "feedbacks",
                queryset=ScoringFeedback.objects.select_related("TeacherID").order_by(
                    "-CreatedAt"
                ),
                to_attr="_pref_feedbacks",
            ),
            Prefetch(
                "review_requests",
                queryset=ReviewRequest.objects.order_by("-CreatedAt"),
                to_attr="_pref_reviews",
            ),
        )
    )

    rows = []
    for answer in answers:
        feedbacks = getattr(answer, "_pref_feedbacks", [])
        latest_feedback = feedbacks[0] if feedbacks else None
        final_feedback = next((fb for fb in feedbacks if fb.IsFinal), None)
        reviews = getattr(answer, "_pref_reviews", [])
        latest_review = reviews[0] if reviews else None
        rows.append(
            (
                answer.AnswerID,
                bool(final_feedback),
                latest_feedback.FeedbackID if latest_feedback else None,
                final_feedback.FeedbackID if final_feedback else None,
                int(getattr(answer, "final_feedback_count", 0)),
                latest_review.ReviewID if latest_review else None,
            )
        )
    return rows


def _bench(label, fn, runs):
    query_counts = []
    timings_ms = []
    row_count = 0

    for _ in range(runs):
        with CaptureQueriesContext(connection) as ctx:
            started = time.perf_counter()
            rows = fn()
            elapsed_ms = (time.perf_counter() - started) * 1000
        timings_ms.append(round(elapsed_ms, 2))
        query_counts.append(len(ctx.captured_queries))
        row_count = len(rows)

    return {
        "label": label,
        "runs": runs,
        "rows": row_count,
        "queries_avg": round(sum(query_counts) / runs, 2),
        "queries_min": min(query_counts),
        "queries_max": max(query_counts),
        "ms_avg": round(sum(timings_ms) / runs, 2),
        "ms_min": min(timings_ms),
        "ms_max": max(timings_ms),
    }


class Command(BaseCommand):
    help = "Benchmark grade_answers queryset: naive vs optimized."

    def add_arguments(self, parser):
        parser.add_argument("--question-id", type=int, required=True)
        parser.add_argument("--teacher-id", type=int, required=True)
        parser.add_argument("--runs", type=int, default=5)

    def handle(self, *args, **options):
        question_id = options["question_id"]
        teacher_id = options["teacher_id"]
        runs = options["runs"]

        if runs < 1:
            raise CommandError("--runs must be >= 1")

        try:
            question = Question.objects.get(QuestionID=question_id)
        except Question.DoesNotExist as exc:
            raise CommandError(f"Question not found: {question_id}") from exc

        try:
            teacher = Teacher.objects.get(TeacherID=teacher_id)
        except Teacher.DoesNotExist as exc:
            raise CommandError(f"Teacher not found: {teacher_id}") from exc

        naive = _bench("naive", lambda: _run_naive(question, teacher), runs=runs)
        optimized = _bench(
            "optimized", lambda: _run_optimized(question, teacher), runs=runs
        )

        improvement = {
            "query_reduction_pct": round(
                (naive["queries_avg"] - optimized["queries_avg"])
                / max(naive["queries_avg"], 1)
                * 100,
                2,
            ),
            "latency_reduction_pct": round(
                (naive["ms_avg"] - optimized["ms_avg"]) / max(naive["ms_avg"], 0.01) * 100,
                2,
            ),
        }

        result = {
            "question_id": question_id,
            "teacher_id": teacher_id,
            "runs": runs,
            "naive": naive,
            "optimized": optimized,
            "improvement": improvement,
        }
        self.stdout.write(json.dumps(result, ensure_ascii=False, indent=2))
