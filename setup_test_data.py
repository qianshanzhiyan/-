# 创建测试数据的脚本
import os
import sys
import django

# 设置Django环境
sys.path.insert(0, r'c:\Users\86131\Downloads\MMStar-main\MMStar-main')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'mmstar.settings')
django.setup()

from users.models import Teacher, Student, Course, Question, StudentCourse, StudentAnswer
from django.contrib.auth.hashers import make_password
from django.utils import timezone

# 创建测试教师
teacher, _ = Teacher.objects.get_or_create(
    Email='teacher@test.com',
    defaults={'Name': '测试教师', 'Password': make_password('123456')}
)
print(f'教师: {teacher.Name} (ID: {teacher.TeacherID})')

# 创建测试学生
student, _ = Student.objects.get_or_create(
    Email='student@test.com',
    defaults={'Name': '测试学生', 'Password': make_password('123456')}
)
print(f'学生: {student.Name} (ID: {student.StudentID})')

# 创建测试课程
course, _ = Course.objects.get_or_create(
    Name='数据库原理',
    defaults={'TeacherID': teacher, 'Description': '数据库课程测试'}
)
print(f'课程: {course.Name} (ID: {course.CourseID})')

# 创建试题
prompt_text = '''你是一名专业的评分员，负责根据标准对主观题答案进行评分。请根据以下试题内容和评分标准，对考生的答案进行打分。

#### **试题内容**  
（5分）试述关系模型的外码约束和普通参照完整性约束的规则。

#### **评分标准**  
- 外码约束规则：若属性F是关系R的外码，它与关系S的主码K相对应（2分），则对于R中每个元组在F上的值必须为S中某个元组的主码值（1分）
- 普通参照完整性规则不要求F是S的主码（1分），取值方面的要求与外码相同（1分）

#### **你的任务**  
根据上述试题内容和评分标准，对考生的答案进行打分，并简要说明扣分原因。

{"score": 4, "reason": "扣分原因说明"}'''

scoring_text = '''- 外码约束规则：若属性F是关系R的外码，它与关系S的主码K相对应（2分），则对于R中每个元组在F上的值必须为S中某个元组的主码值（1分）
- 普通参照完整性规则不要求F是S的主码（1分），取值方面的要求与外码相同（1分）'''

question, _ = Question.objects.get_or_create(
    CourseID=course,
    Title='关系模型的外码约束',
    defaults={
        'Content': '（5分）试述关系模型的外码约束和普通参照完整性约束的规则。',
        'ScoringCriteria': scoring_text,
        'Prompt': prompt_text,
        'IsOpen': True
    }
)
print(f'试题: {question.Title} (ID: {question.QuestionID})')

# 学生加入课程
StudentCourse.objects.get_or_create(StudentID=student, CourseID=course)

# 创建学生答案
answer_content = '''外码约束是指如果属性F是关系R的外码，它参照关系S的主码K，那么R中F的取值必须为S中某元组的主码值或为空。
普通参照完整性约束则要求参照的值必须在被参照表中存在，但对外码是否为主码没有要求。'''

answer, _ = StudentAnswer.objects.get_or_create(
    QuestionID=question,
    StudentID=student,
    defaults={
        'Content': answer_content,
        'SubmittedAt': timezone.now()
    }
)
print(f'学生答案: {answer.AnswerID}')

print('\n=== 测试数据创建完成 ===')
print('\n=== 测试账号 ===')
print('教师: teacher@test.com / 123456')
print('学生: student@test.com / 123456')
print('管理员: admin@example.com / 123456')
