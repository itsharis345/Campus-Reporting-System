from flask import Flask, render_template, request, redirect, url_for, session, flash
from datetime import datetime
import os
from werkzeug.utils import secure_filename

# --- IMPORT HELPERS FROM AI_MODEL ---
from ai_model import (
    load_users, save_users, 
    load_reports, save_reports, 
    ai_classify_report,
    ai_summarize_text  # Make sure this is imported!
)

app = Flask(__name__)
app.secret_key = "super_secret_key_change_this_in_production"

# --- AUTHENTICATION ROUTES ---

@app.route('/')
def home():
    return render_template('home.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        
        users = load_users()
        
        # Check if email exists
        if any(u['email'] == email for u in users):
            flash('Email already registered!', 'error')
            return redirect(url_for('register'))
        
        # Create new user
        new_user = {
            "id": len(users) + 1,
            "name": name,
            "email": email,
            "password": password,
            "role": "student" # Default role
        }
        users.append(new_user)
        save_users(users)
        
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
        
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        users = load_users()
        user = next((u for u in users if u['email'] == email and u['password'] == password), None)
        
        if user:
            session['user_id'] = user['id']
            session['name'] = user['name']
            session['role'] = user['role']
            
            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('student_dashboard'))
        else:
            flash('Invalid credentials!', 'error')
            
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('home'))

# --- STUDENT ROUTES ---

@app.route('/student/dashboard')
def student_dashboard():
    if session.get('role') != 'student':
        return redirect(url_for('login'))
    
    reports = load_reports()
    # Filter only my reports
    my_reports = [r for r in reports if r['user_id'] == session['user_id']]
    
    # Calculate stats
    stats = {
        "total": len(my_reports),
        "pending": sum(1 for r in my_reports if r['status'] == 'Pending'),
        "resolved": sum(1 for r in my_reports if r['status'] == 'Resolved')
    }
    
    # Get recent 3
    recent = sorted(my_reports, key=lambda x: x['id'], reverse=True)[:3]
    
    return render_template('student_dashboard.html', stats=stats, recent_reports=recent)

@app.route('/student/report', methods=['GET', 'POST'])
def report_incident():
    if session.get('role') != 'student':
        return redirect(url_for('login'))
        
    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        
        # --- NEW FILE UPLOAD LOGIC ---
        image_path = "" # Default to empty
        
        # Check if file part exists
        if 'image' in request.files:
            file = request.files['image']
            # If user selected a file
            if file.filename != '':
                filename = secure_filename(file.filename)
                # Save to static/uploads folder
                file.save(os.path.join('static/uploads', filename))
                # Store the path for HTML to use later
                image_path = f"/static/uploads/{filename}"

        # --- AI INTEGRATION ---
        full_text = f"{title}. {description}"
        ai_result = ai_classify_report(full_text)
        
        reports = load_reports()
        new_report = {
            "id": len(reports) + 1,
            "user_id": session['user_id'],
            "reporter_name": session['name'],
            "title": title,
            "description": description,
            "image": image_path,  # Now stores the local path
            "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "status": "Pending",
            "admin_notes": "",
            "ai_summary": "",
            "ai_category": ai_result['category'],
            "ai_priority": ai_result['priority']
        }
        
        reports.append(new_report)
        save_reports(reports)
        
        flash(f"Report Submitted! Priority: {ai_result['priority']}", 'success')
        return redirect(url_for('student_dashboard'))
        
    return render_template('report_incident.html')

@app.route('/student/my-reports')
def student_reports():
    if session.get('role') != 'student':
        return redirect(url_for('login'))
        
    reports = load_reports()
    my_reports = [r for r in reports if r['user_id'] == session['user_id']]
    my_reports.reverse()
    
    return render_template('student_reports.html', reports=my_reports)

# --- ADMIN ROUTES ---

@app.route('/admin/dashboard')
def admin_dashboard():
    if session.get('role') != 'admin':
        return redirect(url_for('login'))
        
    reports = load_reports()
    
    stats = {
        "total": len(reports),
        "pending": sum(1 for r in reports if r['status'] == 'Pending'),
        "resolved": sum(1 for r in reports if r['status'] == 'Resolved'),
        "high_priority": sum(1 for r in reports if r['ai_priority'] == 'High')
    }
    
    recent = sorted(reports, key=lambda x: x['id'], reverse=True)[:5]
    
    return render_template('admin_dashboard.html', stats=stats, reports=recent)

@app.route('/admin/reports')
def admin_reports():
    if session.get('role') != 'admin':
        return redirect(url_for('login'))
        
    reports = load_reports()
    reports.reverse()
    return render_template('admin_reports.html', reports=reports)

@app.route('/report/update/<int:report_id>', methods=['POST'])
def update_report(report_id):
    if session.get('role') != 'admin':
        return redirect(url_for('login'))
        
    reports = load_reports()
    
    for report in reports:
        if report['id'] == report_id:
            report['status'] = request.form.get('status', report['status'])
            report['admin_notes'] = request.form.get('admin_notes', report['admin_notes'])
            break
            
    save_reports(reports)
    flash('Report updated successfully.', 'success')
    return redirect(url_for('report_detail', report_id=report_id))

# --- NEW: AI SUMMARY ROUTE ---
@app.route('/report/summarize/<int:report_id>', methods=['POST'])
def summarize_report(report_id):
    if session.get('role') != 'admin':
        return redirect(url_for('login'))
        
    reports = load_reports()
    
    for report in reports:
        if report['id'] == report_id:
            # Call AI
            summary = ai_summarize_text(report['description'])
            report['ai_summary'] = summary
            break
            
    save_reports(reports)
    flash('AI Summary generated!', 'success')
    return redirect(url_for('report_detail', report_id=report_id))

# --- SHARED ROUTES ---

@app.route('/report/<int:report_id>')
def report_detail(report_id):
    if not session.get('user_id'):
        return redirect(url_for('login'))
        
    reports = load_reports()
    report = next((r for r in reports if r['id'] == report_id), None)
    
    if not report:
        flash('Report not found.', 'error')
        return redirect(url_for('home'))
        
    # Security check
    if session['role'] == 'student' and report['user_id'] != session['user_id']:
        flash('Unauthorized access.', 'error')
        return redirect(url_for('student_dashboard'))
        
    return render_template('report_detail.html', report=report)

@app.route('/settings', methods=['GET', 'POST'])
def settings():
    if not session.get('user_id'):
        return redirect(url_for('login'))
        
    if request.method == 'POST':
        current_pw = request.form['current_password']
        new_pw = request.form['new_password']
        confirm_pw = request.form['confirm_password']
        
        if new_pw != confirm_pw:
            flash('New passwords do not match.', 'error')
            return redirect(url_for('settings'))
            
        users = load_users()
        for user in users:
            if user['id'] == session['user_id']:
                if user['password'] != current_pw:
                    flash('Current password incorrect.', 'error')
                else:
                    user['password'] = new_pw
                    save_users(users)
                    flash('Password updated successfully!', 'success')
                break
                
    return render_template('settings.html')

if __name__ == '__main__':
    app.run(debug=True)