const quizQuestionsElement = document.querySelector('#quiz-questions');
const diagnosticForm = document.querySelector('#diagnostic-form');

if (quizQuestionsElement && diagnosticForm) {
    const questions = JSON.parse(quizQuestionsElement.textContent);
    const answerOptions = document.querySelector('#answer-options');
    const questionNumber = document.querySelector('#question-number');
    const questionTopic = document.querySelector('#question-topic');
    const questionDifficulty = document.querySelector('#question-difficulty');
    const questionTitle = document.querySelector('#question-title');
    const selectionReason = document.querySelector('#question-selection-reason');
    const progressTrack = document.querySelector('.quiz-progress-track');
    const progressFill = document.querySelector('#quiz-progress-fill');
    const previousButton = document.querySelector('#previous-button');
    const nextButton = document.querySelector('#next-button');
    const answersField = document.querySelector('#answers-field');
    const validationMessage = document.querySelector('#quiz-validation');
    const feedbackPanel = document.querySelector('#answer-feedback');
    const feedbackStatus = document.querySelector('#feedback-status');
    const feedbackAnswer = document.querySelector('#feedback-answer');
    const feedbackExplanation = document.querySelector('#feedback-explanation');
    const feedbackTip = document.querySelector('#feedback-tip');
    const totalLabel = document.querySelector('#quiz-total');
    const totalFootnote = document.querySelector('#quiz-total-footnote');
    const quizToken = diagnosticForm.querySelector('[name="quiz_token"]').value;
    const answers = new Map();
    const feedbackByQuestion = new Map();
    let currentIndex = 0;
    let highestAnsweredIndex = -1;
    let totalQuestions = questions.length;

    function renderQuestion() {
        const question = questions[currentIndex];
        if (!question) return;
        questionNumber.textContent = String(currentIndex + 1).padStart(2, '0');
        questionTopic.textContent = question.topic;
        questionDifficulty.textContent = question.difficulty.toUpperCase();
        questionTitle.textContent = question.prompt;
        if (selectionReason) {
            selectionReason.textContent = question.selection_reason || (
                document.body.classList.contains('focused-practice-page')
                    ? 'Focused topic practice continues with a related question.'
                    : ''
            );
        }
        progressFill.style.width = `${((currentIndex + 1) / totalQuestions) * 100}%`;
        progressTrack.setAttribute('aria-valuenow', String(currentIndex + 1));
        totalLabel.textContent = String(totalQuestions).padStart(2, '0');
        totalFootnote.textContent = String(totalQuestions);
        progressTrack.setAttribute('aria-valuemax', String(totalQuestions));
        previousButton.disabled = currentIndex === 0;
        nextButton.disabled = !feedbackByQuestion.has(question.id);
        const answerFeedback = feedbackByQuestion.get(question.id);
        const isFinalQuestion = answerFeedback && !answerFeedback.next_question;
        const practiceMode = document.body.classList.contains('adaptive-practice-page') || document.body.classList.contains('focused-practice-page');
        nextButton.replaceChildren(document.createTextNode(isFinalQuestion ? (practiceMode ? 'Finish practice' : 'View results') : 'Next question'));
        const buttonIcon = document.createElement('span');
        buttonIcon.setAttribute('aria-hidden', 'true');
        buttonIcon.textContent = isFinalQuestion ? '✓' : '→';
        nextButton.append(buttonIcon);
        validationMessage.textContent = '';
        feedbackPanel.hidden = !answerFeedback;
        if (answerFeedback) renderFeedback(question, answerFeedback);
        answerOptions.replaceChildren();

        question.options.forEach((option, optionIndex) => {
            const label = document.createElement('label');
            label.className = 'answer-option';
            const input = document.createElement('input');
            input.type = 'radio';
            input.name = `question-${question.id}`;
            input.value = String(optionIndex);
            input.checked = answers.get(question.id) === optionIndex;
            input.disabled = Boolean(answerFeedback);
            input.setAttribute('aria-label', option);

            const letter = document.createElement('span');
            letter.className = 'option-letter';
            letter.textContent = String.fromCharCode(65 + optionIndex);
            const text = document.createElement('span');
            text.className = 'option-text';
            text.textContent = option;
            const check = document.createElement('span');
            check.className = 'option-check';
            check.setAttribute('aria-hidden', 'true');
            check.textContent = answerFeedback
                ? (optionIndex === answerFeedback.correct_index ? '✓' : optionIndex === answerFeedback.selected_index ? '×' : '')
                : '✓';

            label.append(input, letter, text, check);
            if (input.checked) label.classList.add('is-selected');
            if (answerFeedback && optionIndex === answerFeedback.correct_index) label.classList.add('is-correct');
            if (answerFeedback && optionIndex === answerFeedback.selected_index && !answerFeedback.is_correct) label.classList.add('is-incorrect');
            input.addEventListener('change', () => {
                answers.set(question.id, optionIndex);
                checkAnswer(question, optionIndex);
            });
            answerOptions.append(label);
        });
    }

    function renderFeedback(question, answerFeedback) {
        feedbackPanel.hidden = false;
        feedbackPanel.classList.toggle('feedback-correct', answerFeedback.is_correct);
        feedbackPanel.classList.toggle('feedback-incorrect', !answerFeedback.is_correct);
        feedbackStatus.textContent = answerFeedback.is_correct ? 'Correct — nice work!' : 'Not quite — review this idea.';
        feedbackAnswer.textContent = `Correct answer: ${answerFeedback.correct_answer}`;
        feedbackExplanation.textContent = answerFeedback.explanation;
        feedbackTip.hidden = answerFeedback.is_correct || !answerFeedback.learning_tip;
        feedbackTip.textContent = answerFeedback.learning_tip ? `Quick tip: ${answerFeedback.learning_tip}` : '';
        feedbackPanel.setAttribute('aria-label', `${answerFeedback.is_correct ? 'Correct' : 'Incorrect'}. ${question.topic}.`);
    }

    async function checkAnswer(question, selectedIndex) {
        nextButton.disabled = true;
        validationMessage.textContent = 'Checking your answer…';
        answerOptions.querySelectorAll('.answer-option').forEach((item, index) => {
            item.classList.toggle('is-selected', index === selectedIndex);
        });
        answerOptions.querySelectorAll('input').forEach((input) => { input.disabled = true; });
        try {
            const body = new URLSearchParams({
                quiz_token: quizToken,
                question_id: question.id,
                selected_index: String(selectedIndex),
            });
            const response = await fetch('/quiz/answer', {
                method: 'POST',
                headers: { 'Content-Type': 'application/x-www-form-urlencoded;charset=UTF-8' },
                body,
            });
            const result = await response.json();
            if (!response.ok) throw new Error(result.error || 'Your answer could not be checked.');
            answers.set(question.id, selectedIndex);
            feedbackByQuestion.set(question.id, result);
            highestAnsweredIndex = Math.max(highestAnsweredIndex, currentIndex);
            totalQuestions = result.total;
            if (result.next_question) questions[currentIndex + 1] = result.next_question;
            validationMessage.textContent = '';
            renderQuestion();
        } catch (error) {
            validationMessage.textContent = error.message || 'Connection issue: please try selecting your answer again.';
            answerOptions.querySelectorAll('input').forEach((input) => { input.disabled = false; });
        }
    }

    previousButton.addEventListener('click', () => {
        if (currentIndex > 0) {
            currentIndex -= 1;
            renderQuestion();
        }
    });

    nextButton.addEventListener('click', () => {
        const currentQuestion = questions[currentIndex];
        const currentFeedback = feedbackByQuestion.get(currentQuestion.id);
        if (!currentFeedback) {
            validationMessage.textContent = 'Select an answer to see your feedback first.';
            return;
        }
        if (currentIndex < highestAnsweredIndex) {
            currentIndex += 1;
            renderQuestion();
            questionTitle.focus({ preventScroll: true });
            return;
        }

        if (currentFeedback.next_question) {
            currentIndex += 1;
            questions[currentIndex] = currentFeedback.next_question;
            renderQuestion();
            questionTitle.focus({ preventScroll: true });
            return;
        }

        answersField.value = JSON.stringify(Object.fromEntries(answers));
        diagnosticForm.requestSubmit();
    });

    diagnosticForm.addEventListener('submit', (event) => {
        if (answers.size !== highestAnsweredIndex + 1) {
            event.preventDefault();
            validationMessage.textContent = 'Please complete the current topic sequence before viewing results.';
        }
    });

    renderQuestion();
}

document.querySelectorAll('[data-progress]').forEach((progressBar) => {
    const progress = Number(progressBar.dataset.progress);
    if (Number.isFinite(progress)) {
        progressBar.style.width = `${Math.max(0, Math.min(100, progress))}%`;
    }
});
