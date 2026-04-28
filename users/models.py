# users/models.py - 简化的评阅系统模型

from django.db import models
from django.utils import timezone


class Teacher(models.Model):
    """教师模型"""
    TeacherID = models.AutoField(primary_key=True)
    Name = models.CharField(max_length=50)
    Email = models.EmailField(max_length=100, null=True, unique=True)
    Password = models.CharField(max_length=255, default="123456")
    CreatedAt = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "Teacher"

    def __str__(self):
        return self.Name


class ExamPaper(models.Model):
    """
    教师上传的试卷图片
    支持多张图片组成一份试卷
    """
    PaperID = models.AutoField(primary_key=True)
    TeacherID = models.ForeignKey(
        Teacher, on_delete=models.CASCADE, related_name="exam_papers"
    )
    # 试卷名称/描述
    Name = models.CharField(max_length=100, default="未命名试卷")
    # 试卷图片（支持多张）
    Images = models.JSONField(
        default=list,
        blank=True,
        help_text='图片路径列表 [{"path": "xxx.jpg", "page": 1}]'
    )
    # 是否已拆分为题目
    IsSplit = models.BooleanField(default=False)
    # 上传时间
    UploadedAt = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "ExamPaper"
        ordering = ['-UploadedAt']

    def __str__(self):
        return f"{self.Name} ({self.PaperID})"


class Question(models.Model):
    """
    从试卷中拆分的题目
    一份试卷可以包含多个题目
    """
    QuestionID = models.AutoField(primary_key=True)
    PaperID = models.ForeignKey(
        ExamPaper, on_delete=models.CASCADE, related_name="questions"
    )
    # 题号（如：1, 2, 3...）
    QuestionNo = models.PositiveIntegerField()
    # 题目内容（从图片中提取或手动输入）
    Content = models.TextField()
    # 满分分值
    FullScore = models.FloatField(default=10)
    # 创建时间
    CreatedAt = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "Question"
        ordering = ['QuestionNo']
        unique_together = ('PaperID', 'QuestionNo')

    def __str__(self):
        return f"第{self.QuestionNo}题 - {self.Content[:30]}..."


class GradingTask(models.Model):
    """
    待批阅任务
    每道题目对应一个批阅任务
    """
    STATUS_CHOICES = (
        ("pending", "待批阅"),
        ("graded", "已批阅"),
    )

    TaskID = models.AutoField(primary_key=True)
    QuestionID = models.ForeignKey(
        Question, on_delete=models.CASCADE, related_name="grading_tasks"
    )
    TeacherID = models.ForeignKey(
        Teacher, on_delete=models.CASCADE, related_name="grading_tasks"
    )
    # 学生姓名
    StudentName = models.CharField(max_length=50)
    # 学生作答图片（多张）
    AnswerImages = models.JSONField(
        default=list,
        blank=True,
        help_text='作答图片路径列表 [{"path": "xxx.jpg", "page": 1}]'
    )
    # 状态
    Status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    # 创建时间
    CreatedAt = models.DateTimeField(default=timezone.now)
    # 批阅时间
    GradedAt = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "GradingTask"
        ordering = ['-CreatedAt']

    def __str__(self):
        return f"Task {self.TaskID} - {self.StudentName} Q{self.QuestionID.QuestionNo}"


class ScoringFeedback(models.Model):
    """
    评分反馈
    记录教师对每个批阅任务的评分和评语
    """
    FeedbackID = models.AutoField(primary_key=True)
    TaskID = models.ForeignKey(
        GradingTask, on_delete=models.CASCADE, related_name="feedbacks"
    )
    # 分数
    Score = models.FloatField()
    # 评语
    Comment = models.TextField(blank=True, null=True)
    # 批阅教师
    TeacherID = models.ForeignKey(
        Teacher, on_delete=models.SET_NULL, null=True
    )
    # 创建时间
    CreatedAt = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "ScoringFeedback"

    def __str__(self):
        return f"Feedback {self.FeedbackID} - Score: {self.Score}"
