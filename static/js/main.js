document.addEventListener('DOMContentLoaded', function() {
    // Add Question functionality
    function addQuestion(courseId) {
        fetch(`/instructor/add_question/${courseId}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                alert('Question added successfully!');
                location.reload(); // Refresh to show changes
            } else {
                alert('Failed to add question: ' + data.message);
            }
        })
        .catch(error => console.error('Error:', error));
    }

    // Add Quiz functionality (if needed, though currently a link)
    function createQuiz(courseId) {
        fetch(`/instructor/create_quiz/${courseId}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                alert('Quiz created successfully!');
                location.reload();
            } else {
                alert('Failed to create quiz: ' + data.message);
            }
        })
        .catch(error => console.error('Error:', error));
    }

    // Attach event listeners if using buttons instead of forms
    document.querySelectorAll('.add-question-btn').forEach(button => {
        button.addEventListener('click', function(e) {
            e.preventDefault();
            const courseId = this.getAttribute('data-course-id');
            addQuestion(courseId);
        });
    });

    // Note: The "Add Quiz" is currently a link; convert to button if using JavaScript
});