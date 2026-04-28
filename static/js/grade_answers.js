// static/js/grade_answers.js

document.addEventListener('DOMContentLoaded', function () {
    const courseEl = document.getElementById('course-id');
    const questionEl = document.getElementById('question-id');
    if (!courseEl || !questionEl) {
        console.error('grade_answers: 缺少 course-id / question-id 节点');
        return;
    }
    const course_id = JSON.parse(courseEl.textContent);
    const question_id = JSON.parse(questionEl.textContent);
    const questionTypeEl = document.getElementById('question-type');
    const questionType = questionTypeEl ? (questionTypeEl.value || 'subjective') : 'subjective';

    const selectAll = document.getElementById('select-all-answers');
    if (selectAll) {
        selectAll.addEventListener('change', function () {
            document.querySelectorAll('.answer-checkbox').forEach(cb => {
                cb.checked = selectAll.checked;
            });
        });
        document.querySelectorAll('.answer-checkbox').forEach(function (cb) {
            cb.addEventListener('change', function () {
                const all = document.querySelectorAll('.answer-checkbox');
                const checked = document.querySelectorAll('.answer-checkbox:checked');
                selectAll.checked = all.length > 0 && checked.length === all.length;
            });
        });
    }

    // 默认勾选全部答案，避免用户未勾选时误以为「按钮坏了」
    const answerBoxes = document.querySelectorAll('.answer-checkbox');
    answerBoxes.forEach(cb => { cb.checked = true; });
    if (selectAll && answerBoxes.length > 0) {
        selectAll.checked = true;
    }

    const batchBtn = document.getElementById('batch-grade-btn');
    if (!batchBtn) {
        console.error('grade_answers: 未找到 batch-grade-btn');
        return;
    }

    batchBtn.addEventListener('click', function () {
        let selectedCheckboxes = Array.from(document.querySelectorAll('.answer-checkbox:checked'));
        let selectedAnswers = selectedCheckboxes.map(cb => cb.value);
        const modelChoiceEl = document.getElementById('model_choice');
        let modelChoice = modelChoiceEl ? modelChoiceEl.value : '';

        if (selectedAnswers.length === 0) {
            alert('请选择至少一个学生答案进行评分。');
            return;
        }

        if (questionType !== 'objective' && !modelChoice) {
            alert('请选择一个可用的大模型进行评分。');
            return;
        }

        const confirmText = questionType === 'objective'
            ? '该题将按标准答案执行规则判分，是否继续？'
            : '确定使用选择的大模型进行批量智能评分吗？';
        if (!confirm(confirmText)) {
            return;
        }

        // 禁用按钮以防止重复提交
        this.disabled = true;
        this.innerText = '评分中...';

        // 创建 URLSearchParams 实例并正确添加多个 'answer_ids[]'
        let params = new URLSearchParams();
        selectedAnswers.forEach(id => params.append('answer_ids[]', id));
        if (modelChoice) {
            params.append('model_choice', modelChoice);  // 这里传递的是 API Key 的 ID
        }

        const cfg = document.getElementById('batch-grade-config');
        const batchPath = cfg && cfg.dataset.batchUrl
            ? cfg.dataset.batchUrl
            : `/teacher_course/${course_id}/question/${question_id}/batch_ai_grade/`;

        // 发送 AJAX 请求进行批量评分
        fetch(batchPath, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded',
                'X-CSRFToken': getCsrfToken(),
            },
            body: params.toString()
        })
        .then(response => {
            const ct = response.headers.get('content-type') || '';
            if (!response.ok) {
                return response.text().then(t => {
                    throw new Error('HTTP ' + response.status + (t ? ': ' + t.slice(0, 200) : ''));
                });
            }
            if (!ct.includes('application/json')) {
                return response.text().then(t => {
                    throw new Error('服务器未返回 JSON，可能接口地址不对或登录已过期。');
                });
            }
            return response.json();
        })
        .then(data => {
            if (data.status === 'success') {
                // 遍历评分结果并更新界面上的评价状态
                for (let answer_id in data.results) {
                    let row = document.getElementById(`row-${answer_id}`);
                    if (row) {
                        let statusCell = row.querySelector('td:nth-child(7)');
                        let feedback = data.results[answer_id];
                        if (feedback.status === 'success') {
                            statusCell.innerHTML = '<span class="badge bg-success">✅ 已评价</span>';
                        } else if (feedback.status === 'error') {
                            statusCell.innerHTML = `<span class="badge bg-warning">⚠️ ${feedback.message}</span>`;
                        } else {
                            statusCell.innerHTML = '<span class="badge bg-secondary">❌ 未评价</span>';
                        }
                    }
                }

                alert('批量智能评分完成。');
            } else {
                alert(`批量智能评分失败：${data.message}`);
            }

            // 重置按钮状态
            let batchBtn = document.getElementById('batch-grade-btn');
            batchBtn.disabled = false;
            batchBtn.innerText = '批量智能评分';
        })
        .catch(error => {
            console.error('错误:', error);
            alert('批量智能评分过程中发生错误：' + (error && error.message ? error.message : String(error)));

            // 重置按钮状态
            let batchBtn = document.getElementById('batch-grade-btn');
            batchBtn.disabled = false;
            batchBtn.innerText = '批量智能评分';
        });
    });

    const batchPublishBtn = document.getElementById('batch-publish-btn');
    if (batchPublishBtn) {
        batchPublishBtn.addEventListener('click', function () {
            const selectedCheckboxes = Array.from(document.querySelectorAll('.answer-checkbox:checked'));
            const selectedAnswers = selectedCheckboxes.map(cb => cb.value);
            if (selectedAnswers.length === 0) {
                alert('请至少勾选一份答卷。');
                return;
            }
            if (!confirm('确定将所选答卷上您的「教师草稿」批量发布吗？')) {
                return;
            }
            const visEl = document.getElementById('batch-publish-visible');
            const cfg = document.getElementById('batch-grade-config');
            const publishPath = cfg && cfg.dataset.publishUrl
                ? cfg.dataset.publishUrl
                : `/teacher_course/${course_id}/question/${question_id}/batch_publish_feedback/`;

            batchPublishBtn.disabled = true;
            batchPublishBtn.innerText = '发布中…';

            const params = new URLSearchParams();
            selectedAnswers.forEach(id => params.append('answer_ids[]', id));
            if (visEl && visEl.value) {
                params.append('student_visible_at', visEl.value);
            }

            fetch(publishPath, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/x-www-form-urlencoded',
                    'X-CSRFToken': getCsrfToken(),
                },
                body: params.toString(),
            })
                .then(response => {
                    const ct = response.headers.get('content-type') || '';
                    if (!response.ok) {
                        return response.text().then(t => {
                            throw new Error('HTTP ' + response.status + (t ? ': ' + t.slice(0, 200) : ''));
                        });
                    }
                    if (!ct.includes('application/json')) {
                        return response.text().then(t => {
                            throw new Error('服务器未返回 JSON，可能登录已过期。');
                        });
                    }
                    return response.json();
                })
                .then(data => {
                    if (data.status === 'success') {
                        alert(`批量发布完成：成功 ${data.published || 0} 份。`);
                        window.location.reload();
                    } else {
                        alert(`批量发布失败：${data.message || '未知错误'}`);
                    }
                })
                .catch(err => {
                    console.error(err);
                    alert('批量发布出错：' + (err && err.message ? err.message : String(err)));
                })
                .finally(() => {
                    batchPublishBtn.disabled = false;
                    batchPublishBtn.innerText = '批量发布已选草稿';
                });
        });
    }
});

function getCsrfToken() {
    const fromCookie = getCookie('csrftoken');
    if (fromCookie) return fromCookie;
    const input = document.querySelector('[name=csrfmiddlewaretoken]');
    return input ? input.value : '';
}

// 辅助函数：获取指定名称的 Cookie
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        let cookies = document.cookie.split(';');
        for (let cookie of cookies) {
            cookie = cookie.trim();
            // 判断 Cookie 是否以指定名称开头
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}