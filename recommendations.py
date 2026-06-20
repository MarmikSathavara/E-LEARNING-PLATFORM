from models import Course, Enrollment

def get_recommendations(user_id, top_k=5):
    courses = Course.query.all()
    if not courses:
        return []
    
    user_enrollments = Enrollment.query.filter_by(user_id=user_id).all()
    if not user_enrollments:
        return courses[:top_k]
    
    enrolled_course_ids = [e.course_id for e in user_enrollments]
    enrolled_categories = {c.category_id for c in Course.query.filter(Course.id.in_(enrolled_course_ids)).all()}
    recommended_courses = Course.query.filter(Course.category_id.in_(enrolled_categories)).all()
    
    if len(recommended_courses) < top_k:
        recommended_courses = courses[:top_k]
    
    return recommended_courses[:top_k]