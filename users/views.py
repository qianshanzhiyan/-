# users/views.py - 简化的评阅系统视图

from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.hashers import check_password, make_password
from django.conf import settings
from django.utils import timezone
from django.contrib import messages
import os
import json
import uuid

from .models import Teacher, ExamPaper, Question, GradingTask, ScoringFeedback


# ==================== 认证相关 ====================

@csrf_exempt
def login(request):
    """登录页面"""
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')

        try:
            teacher = Teacher.objects.get(Email=email)
            if teacher.Password == password:  # 简单比对，生产环境应加密
                request.session['teacher_id'] = teacher.TeacherID
                request.session['teacher_name'] = teacher.Name
                return redirect('teacher_dashboard')
            else:
                messages.error(request, '密码错误')
        except Teacher.DoesNotExist:
            messages.error(request, '用户不存在')

    return render(request, 'login.html')


def logout(request):
    """退出登录"""
    request.session.flush()
    return redirect('login')


@csrf_exempt
def register(request):
    """注册页面"""
    if request.method == 'POST':
        name = request.POST.get('name')
        email = request.POST.get('email')
        password = request.POST.get('password')

        if Teacher.objects.filter(Email=email).exists():
            messages.error(request, '邮箱已被注册')
            return redirect('register')

        teacher = Teacher.objects.create(
            Name=name,
            Email=email,
            Password=password
        )
        request.session['teacher_id'] = teacher.TeacherID
        request.session['teacher_name'] = teacher.Name
        return redirect('teacher_dashboard')

    return render(request, 'register.html')


def check_login(request):
    """检查登录状态"""
    if 'teacher_id' not in request.session:
        return redirect('login')
    return None


# ==================== 教师端主页 ====================

def teacher_dashboard(request):
    """教师端仪表盘"""
    redirect_response = check_login(request)
    if redirect_response:
        return redirect_response

    teacher_id = request.session['teacher_id']

    # 统计数据
    total_papers = ExamPaper.objects.filter(TeacherID=teacher_id).count()
    total_questions = Question.objects.filter(PaperID__TeacherID=teacher_id).count()
    pending_tasks = GradingTask.objects.filter(
        QuestionID__PaperID__TeacherID=teacher_id,
        Status='pending'
    ).count()
    graded_tasks = GradingTask.objects.filter(
        QuestionID__PaperID__TeacherID=teacher_id,
        Status='graded'
    ).count()

    context = {
        'teacher_name': request.session.get('teacher_name'),
        'total_papers': total_papers,
        'total_questions': total_questions,
        'pending_tasks': pending_tasks,
        'graded_tasks': graded_tasks,
    }
    return render(request, 'teacher_dashboard.html', context)


# ==================== 试卷管理 ====================

def upload_exam_paper(request):
    """上传试卷图片（支持多张）"""
    redirect_response = check_login(request)
    if redirect_response:
        return redirect_response

    if request.method == 'POST':
        teacher_id = request.session['teacher_id']
        teacher = Teacher.objects.get(TeacherID=teacher_id)
        paper_name = request.POST.get('paper_name', '未命名试卷')
        files = request.FILES.getlist('images')

        if not files:
            messages.error(request, '请至少上传一张图片')
            return redirect('upload_exam_paper')

        # 创建试卷记录
        paper = ExamPaper.objects.create(
            TeacherID=teacher,
            Name=paper_name,
            IsSplit=False
        )

        # 保存图片
        images_info = []
        media_root = settings.MEDIA_ROOT
        upload_dir = os.path.join(media_root, 'exam_papers', str(paper.PaperID))
        os.makedirs(upload_dir, exist_ok=True)

        for i, file in enumerate(files):
            filename = f"{uuid.uuid4().hex}_{file.name}"
            filepath = os.path.join(upload_dir, filename)

            with open(filepath, 'wb+') as destination:
                for chunk in file.chunks():
                    destination.write(chunk)

            # 存储相对路径
            relative_path = f"exam_papers/{str(paper.PaperID)}/{filename}"
            images_info.append({
                "path": relative_path,
                "page": i + 1
            })

        paper.Images = images_info
        paper.save()

        messages.success(request, f'试卷上传成功！共 {len(files)} 张图片')
        return redirect('paper_detail', paper_id=paper.PaperID)

    return render(request, 'upload_exam_paper.html')


def paper_list(request):
    """试卷列表"""
    redirect_response = check_login(request)
    if redirect_response:
        return redirect_response

    teacher_id = request.session['teacher_id']
    papers = ExamPaper.objects.filter(TeacherID=teacher_id).order_by('-UploadedAt')

    return render(request, 'paper_list.html', {'papers': papers})


def paper_detail(request, paper_id):
    """试卷详情 - 查看试卷图片"""
    redirect_response = check_login(request)
    if redirect_response:
        return redirect_response

    paper = get_object_or_404(ExamPaper, PaperID=paper_id)
    questions = paper.questions.all()

    return render(request, 'paper_detail.html', {
        'paper': paper,
        'questions': questions
    })


def delete_paper(request, paper_id):
    """删除试卷"""
    redirect_response = check_login(request)
    if redirect_response:
        return redirect_response

    paper = get_object_or_404(ExamPaper, PaperID=paper_id)
    paper.delete()
    messages.success(request, '试卷已删除')
    return redirect('paper_list')


# ==================== 题目拆分 ====================

def split_questions(request, paper_id):
    """拆分题目 - 将试卷按题号拆分为多个题目"""
    redirect_response = check_login(request)
    if redirect_response:
        return redirect_response

    paper = get_object_or_404(ExamPaper, PaperID=paper_id)

    if request.method == 'POST':
        # 获取拆分数据
        questions_data = json.loads(request.POST.get('questions_data', '[]'))

        # 删除旧题目
        paper.questions.all().delete()

        # 创建新题目
        for q_data in questions_data:
            Question.objects.create(
                PaperID=paper,
                QuestionNo=q_data['question_no'],
                Content=q_data['content'],
                FullScore=q_data.get('full_score', 10)
            )

        paper.IsSplit = True
        paper.save()

        messages.success(request, '题目拆分成功！')
        return redirect('paper_detail', paper_id=paper_id)

    # 获取试卷图片
    images = paper.Images

    return render(request, 'split_questions.html', {
        'paper': paper,
        'images': images
    })


def add_question(request, paper_id):
    """添加单个题目"""
    redirect_response = check_login(request)
    if redirect_response:
        return redirect_response

    paper = get_object_or_404(ExamPaper, PaperID=paper_id)

    if request.method == 'POST':
        question_no = int(request.POST.get('question_no'))
        content = request.POST.get('content')
        full_score = float(request.POST.get('full_score', 10))

        question = Question.objects.create(
            PaperID=paper,
            QuestionNo=question_no,
            Content=content,
            FullScore=full_score
        )

        paper.IsSplit = True
        paper.save()

        return JsonResponse({'success': True, 'question_id': question.QuestionID})

    return redirect('paper_detail', paper_id=paper_id)


def delete_question(request, question_id):
    """删除题目"""
    redirect_response = check_login(request)
    if redirect_response:
        return redirect_response

    question = get_object_or_404(Question, QuestionID=question_id)
    paper_id = question.PaperID.PaperID
    question.delete()

    return redirect('paper_detail', paper_id=paper_id)


# ==================== 待批阅任务管理 ====================

def import_grading_tasks(request, paper_id):
    """导入待批阅任务 - 将试卷的题目导入为待批阅任务"""
    redirect_response = check_login(request)
    if redirect_response:
        return redirect_response

    paper = get_object_or_404(ExamPaper, PaperID=paper_id)

    if request.method == 'POST':
        teacher_id = request.session['teacher_id']
        teacher = Teacher.objects.get(TeacherID=teacher_id)

        # 获取学生作答数据
        tasks_data = json.loads(request.POST.get('tasks_data', '[]'))

        for task_data in tasks_data:
            question = get_object_or_404(Question, QuestionID=task_data['question_id'])

            GradingTask.objects.create(
                QuestionID=question,
                TeacherID=teacher,
                StudentName=task_data['student_name'],
                AnswerImages=task_data.get('answer_images', []),
                Status='pending'
            )

        messages.success(request, f'成功导入 {len(tasks_data)} 个待批阅任务！')
        return redirect('grading_task_list')

    # 获取试卷的题目
    questions = paper.questions.all()

    return render(request, 'import_grading_tasks.html', {
        'paper': paper,
        'questions': questions
    })


def grading_task_list(request):
    """待批阅任务列表"""
    redirect_response = check_login(request)
    if redirect_response:
        return redirect_response

    teacher_id = request.session['teacher_id']

    # 筛选条件
    status_filter = request.GET.get('status', '')
    question_filter = request.GET.get('question', '')

    tasks = GradingTask.objects.filter(TeacherID=teacher_id)

    if status_filter:
        tasks = tasks.filter(Status=status_filter)
    if question_filter:
        tasks = tasks.filter(QuestionID=question_filter)

    tasks = tasks.select_related('QuestionID', 'QuestionID__PaperID').order_by('-CreatedAt')

    # 获取该教师所有试卷的题目，用于筛选
    papers = ExamPaper.objects.filter(TeacherID=teacher_id, IsSplit=True)
    questions = Question.objects.filter(PaperID__in=papers)

    return render(request, 'grading_task_list.html', {
        'tasks': tasks,
        'questions': questions,
        'status_filter': status_filter,
        'question_filter': question_filter
    })


def delete_grading_task(request, task_id):
    """删除待批阅任务"""
    redirect_response = check_login(request)
    if redirect_response:
        return redirect_response

    task = get_object_or_404(GradingTask, TaskID=task_id)
    task.delete()

    messages.success(request, '任务已删除')
    return redirect('grading_task_list')


# ==================== 批改功能 ====================

def grade_task(request, task_id):
    """批改单个任务"""
    redirect_response = check_login(request)
    if redirect_response:
        return redirect_response

    task = get_object_or_404(GradingTask, TaskID=task_id)
    teacher_id = request.session['teacher_id']
    teacher = Teacher.objects.get(TeacherID=teacher_id)

    if request.method == 'POST':
        score = float(request.POST.get('score', 0))
        comment = request.POST.get('comment', '')

        # 保存评分
        feedback = ScoringFeedback.objects.create(
            TaskID=task,
            Score=score,
            Comment=comment,
            TeacherID=teacher
        )

        # 更新任务状态
        task.Status = 'graded'
        task.GradedAt = timezone.now()
        task.save()

        messages.success(request, '批改完成！')
        return redirect('grading_task_list')

    return render(request, 'grade_task.html', {
        'task': task
    })


def batch_import_tasks(request, paper_id):
    """批量导入待批阅任务（通过上传图片或手动输入）"""
    redirect_response = check_login(request)
    if redirect_response:
        return redirect_response

    paper = get_object_or_404(ExamPaper, PaperID=paper_id)
    teacher_id = request.session['teacher_id']
    teacher = Teacher.objects.get(TeacherID=teacher_id)

    if request.method == 'POST':
        question_id = int(request.POST.get('question_id'))
        student_names = request.POST.get('student_names', '')
        files = request.FILES.getlist('images')

        question = get_object_or_404(Question, QuestionID=question_id)

        # 按行分割学生姓名
        names = [n.strip() for n in student_names.split('\n') if n.strip()]

        # 如果上传了图片，为每个学生创建一个任务
        if files and names:
            # 按顺序分配图片给每个学生
            for i, name in enumerate(names):
                images_info = []

                # 为每个学生分配一张图片（循环使用）
                file_idx = i % len(files)
                file = files[file_idx]

                filename = f"{uuid.uuid4().hex}_{file.name}"
                media_root = settings.MEDIA_ROOT
                upload_dir = os.path.join(media_root, 'student_answers', str(paper.PaperID))
                os.makedirs(upload_dir, exist_ok=True)
                filepath = os.path.join(upload_dir, filename)

                with open(filepath, 'wb+') as destination:
                    for chunk in file.chunks():
                        destination.write(chunk)

                relative_path = f"student_answers/{str(paper.PaperID)}/{filename}"
                images_info.append({"path": relative_path, "page": 1})

                GradingTask.objects.create(
                    QuestionID=question,
                    TeacherID=teacher,
                    StudentName=name,
                    AnswerImages=images_info,
                    Status='pending'
                )
        elif names:
            # 只输入姓名，没有图片
            for name in names:
                GradingTask.objects.create(
                    QuestionID=question,
                    TeacherID=teacher,
                    StudentName=name,
                    AnswerImages=[],
                    Status='pending'
                )

        messages.success(request, f'成功导入 {len(names)} 个待批阅任务！')
        return redirect('grading_task_list')

    questions = paper.questions.all()

    return render(request, 'batch_import_tasks.html', {
        'paper': paper,
        'questions': questions
    })


# ==================== 统计页面 ====================

def grading_statistics(request):
    """批改统计"""
    redirect_response = check_login(request)
    if redirect_response:
        return redirect_response

    teacher_id = request.session['teacher_id']

    # 按题目统计
    papers = ExamPaper.objects.filter(TeacherID=teacher_id, IsSplit=True)

    stats = []
    for paper in papers:
        for question in paper.questions.all():
            total = question.grading_tasks.count()
            graded = question.grading_tasks.filter(Status='graded').count()
            pending = total - graded

            # 计算平均分
            feedbacks = ScoringFeedback.objects.filter(
                TaskID__QuestionID=question,
                TaskID__Status='graded'
            )
            avg_score = 0
            if feedbacks.exists():
                avg_score = sum(f.Score for f in feedbacks) / len(feedbacks)

            stats.append({
                'paper_name': paper.Name,
                'question_no': question.QuestionNo,
                'full_score': question.FullScore,
                'total': total,
                'graded': graded,
                'pending': pending,
                'avg_score': round(avg_score, 1) if avg_score else 0
            })

    return render(request, 'grading_statistics.html', {'stats': stats})


# ==================== API 接口 ====================

@csrf_exempt
def upload_answer_image(request, task_id):
    """为待批阅任务上传学生作答图片"""
    if 'teacher_id' not in request.session:
        return JsonResponse({'success': False, 'error': '未登录'})

    task = get_object_or_404(GradingTask, TaskID=task_id)
    file = request.FILES.get('image')

    if not file:
        return JsonResponse({'success': False, 'error': '没有上传文件'})

    filename = f"{uuid.uuid4().hex}_{file.name}"
    media_root = settings.MEDIA_ROOT
    upload_dir = os.path.join(media_root, 'student_answers', str(task.QuestionID.PaperID.PaperID))
    os.makedirs(upload_dir, exist_ok=True)
    filepath = os.path.join(upload_dir, filename)

    with open(filepath, 'wb+') as destination:
        for chunk in file.chunks():
            destination.write(chunk)

    relative_path = f"student_answers/{str(task.QuestionID.PaperID.PaperID)}/{filename}"

    # 添加到任务的图片列表
    images = task.AnswerImages or []
    images.append({"path": relative_path, "page": len(images) + 1})
    task.AnswerImages = images
    task.save()

    return JsonResponse({'success': True, 'path': relative_path})
