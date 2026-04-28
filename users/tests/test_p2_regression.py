"""P2 回归：批注 JSON、审计日志、学生可见性辅助函数。"""

import json

from django.contrib.auth.hashers import make_password
from django.db.models import Q
from django.test import Client, TestCase
from django.urls import reverse

from users.models import (
    Course,
    Question,
    ScoringFeedback,
    SecurityAuditLog,
    Student,
    StudentAnswer,
    Teacher,
)
from users.views import _parse_image_annotations_post, _student_visible_feedback_q


class ParseImageAnnotationsTests(TestCase):
    def test_accepts_normalized_point(self):
        class R:
            POST = {"image_annotations_json": json.dumps([{"page": 1, "imageKey": "legacy", "nx": 0.5, "ny": 0.25, "rubricId": "", "note": "x"}])}

        out = _parse_image_annotations_post(R(), set())
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["nx"], 0.5)
        self.assertEqual(out[0]["note"], "x")

    def test_filters_unknown_rubric(self):
        class R:
            POST = {
                "image_annotations_json": json.dumps(
                    [
                        {"page": 1, "imageKey": "1", "nx": 0.1, "ny": 0.1, "rubricId": "r1", "note": ""},
                        {"page": 1, "imageKey": "1", "nx": 0.2, "ny": 0.2, "rubricId": "bad", "note": ""},
                    ]
                )
            }

        out = _parse_image_annotations_post(R(), {"r1"})
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["rubricId"], "r1")


class P2GradingAnnotationHttpTests(TestCase):
    def setUp(self):
        self.teacher = Teacher.objects.create(
            Name="T", Email="t2@t.com", Password=make_password("pw")
        )
        self.course = Course.objects.create(TeacherID=self.teacher, Name="C1")
        self.question = Question.objects.create(
            CourseID=self.course,
            Title="Q1",
            Content="body",
            IsOpen=True,
        )
        self.student = Student.objects.create(
            Name="S", Email="s2@t.com", Password=make_password("pw")
        )
        self.answer = StudentAnswer.objects.create(
            QuestionID=self.question,
            StudentID=self.student,
            Content="ans",
        )

    def test_publish_saves_image_annotations(self):
        ann = [
            {
                "page": 1,
                "imageKey": "legacy",
                "nx": 0.1,
                "ny": 0.2,
                "rubricId": "",
                "note": "",
            }
        ]
        client = Client()
        s = client.session
        s["teacher_id"] = self.teacher.TeacherID
        s.save()
        url = reverse(
            "view_and_grade_answer",
            args=[self.course.CourseID, self.question.QuestionID, self.answer.AnswerID],
        )
        resp = client.post(
            url,
            {
                "Score": "0",
                "Feedback": "ok",
                "grading_action": "publish",
                "image_annotations_json": json.dumps(ann),
            },
        )
        self.assertEqual(resp.status_code, 302)
        fb = ScoringFeedback.objects.get(AnswerID=self.answer, TeacherID=self.teacher)
        self.assertEqual(fb.ImageAnnotations, ann)


class P2AuditLogTests(TestCase):
    def test_login_failed_writes_audit(self):
        c = Client()
        c.post(
            reverse("login"),
            {"role": "teacher", "email": "missing@x.com", "password": "nope"},
        )
        self.assertTrue(SecurityAuditLog.objects.filter(Action="login_failed").exists())


class StudentVisibleQTests(TestCase):
    def test_returns_q_object(self):
        from django.utils import timezone

        q = _student_visible_feedback_q(timezone.now())
        self.assertIsInstance(q, Q)
