# users/urls.py - 简化的评阅系统路由

from django.urls import path
from . import views

urlpatterns = [
    # 认证相关
    path('', views.login, name='home'),
    path('login/', views.login, name='login'),
    path('logout/', views.logout, name='logout'),
    path('register/', views.register, name='register'),

    # 教师端主页
    path('teacher/dashboard/', views.teacher_dashboard, name='teacher_dashboard'),

    # 试卷管理
    path('teacher/paper/upload/', views.upload_exam_paper, name='upload_exam_paper'),
    path('teacher/papers/', views.paper_list, name='paper_list'),
    path('teacher/paper/<int:paper_id>/', views.paper_detail, name='paper_detail'),
    path('teacher/paper/<int:paper_id>/delete/', views.delete_paper, name='delete_paper'),
    path('teacher/paper/<int:paper_id>/split/', views.split_questions, name='split_questions'),
    path('teacher/paper/<int:paper_id>/import/', views.import_grading_tasks, name='import_grading_tasks'),
    path('teacher/paper/<int:paper_id>/batch-import/', views.batch_import_tasks, name='batch_import_tasks'),

    # 题目管理
    path('teacher/question/<int:question_id>/delete/', views.delete_question, name='delete_question'),
    path('teacher/paper/<int:paper_id>/add-question/', views.add_question, name='add_question'),

    # 待批阅任务
    path('teacher/tasks/', views.grading_task_list, name='grading_task_list'),
    path('teacher/task/<int:task_id>/delete/', views.delete_grading_task, name='delete_grading_task'),
    path('teacher/task/<int:task_id>/grade/', views.grade_task, name='grade_task'),

    # 统计
    path('teacher/statistics/', views.grading_statistics, name='grading_statistics'),

    # API
    path('api/task/<int:task_id>/upload-image/', views.upload_answer_image, name='upload_answer_image'),
]
