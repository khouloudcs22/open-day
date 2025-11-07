from flask import Flask, render_template, request, redirect, url_for, session, abort, make_response, jsonify
import os
from pathlib import Path
import base64
import random
from datetime import datetime, timedelta
import json
from functools import wraps

app = Flask(__name__)
app.secret_key = 'marceline_vampire_queen_secure_2024'
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=2)

# ===== SAFE SQL INJECTION WHITELIST =====
SAFE_SQLI_WHITELIST = {
    "' OR '1'='1' -- ": {
        "name": "Classic Tautology",
        "risk": "Critical",
        "year": "1998",
        "complexity": "Beginner",
        "description": "Basic always-true condition with comment termination"
    },
    "' OR '1'='1": {
        "name": "Basic Bypass", 
        "risk": "Critical",
        "year": "1999",
        "complexity": "Beginner",
        "description": "Simple tautology without comment"
    },
    "admin'--": {
        "name": "Comment Injection",
        "risk": "High", 
        "year": "2002",
        "complexity": "Intermediate",
        "description": "Username comment injection"
    },
    "' OR 1=1--": {
        "name": "Boolean-Based",
        "risk": "Critical",
        "year": "2003",
        "complexity": "Beginner",
        "description": "Numeric always-true condition"
    },
    "admin' OR '1'='1'--": {
        "name": "Compound Attack",
        "risk": "High",
        "year": "2005", 
        "complexity": "Intermediate",
        "description": "Combined username and tautology"
    },
    "' UNION SELECT 1,2,3--": {
        "name": "Union-Based",
        "risk": "Critical",
        "year": "2004",
        "complexity": "Advanced",
        "description": "Union query for data extraction"
    }
}

# ===== ADVANCED PATH TRAVERSAL TOKENS =====
PATH_TRAVERSAL_TOKENS = {
    1: "..%2f..%2fmarceline_secret_01",  # HTML comment
    2: "..%5c..%5cmarceline_secret_02",  # CSS comment  
    3: "....//....//marceline_secret_03", # JavaScript
    4: "..\\..\\marceline_secret_04",     # Image metadata
    5: "%2e%2e%2f%2e%2e%2fmarceline_secret_05", # Audio metadata
    6: "..%c0%af..%c0%afmarceline_secret_06", # Network tab
    7: "..%255c..%255cmarceline_secret_07", # Local storage
    8: "....\\\\....\\\\marceline_secret_08", # Session storage
    9: "..%2f%2e%2e%2fmarceline_secret_09", # Cookie value
    10: "..%252f..%252fmarceline_secret_10" # Response header
}

# ===== MARCELLINE'S SECRET HISTORY =====
MARCELLINE_HISTORY = {
    1: {
        "title": "THE BEGINNING OF DARKNESS",
        "era": "Pre-Mushroom War - 1000 Years Ago",
        "content": """
        I remember the world before the crimson skies. When cities touched the clouds and humans believed they were eternal. 
        My mother would sing old songs while cooking dinner, completely unaware that our world was about to end.
        
        The Mushroom War didn't start with explosions, but with a slow decay that turned technology to rust and hope to dust. 
        I was there when the last sunset painted the sky blood red - the final beautiful moment before everything changed forever.
        """,
        "media": "memory_1",
        "mood": "Nostalgic Terror",
        "secret": "First hunger pains began three days after the bombs fell",
        "hint": "The next token is hidden where developers leave notes"
    },
    2: {
        "title": "VAMPIRE TRANSFORMATION", 
        "era": "Post-Apocalyptic Dawn - 900 Years Ago",
        "content": """
        The change came slowly. First came the dreams of blood, then the sunlight sensitivity. I fought the hunger for months, 
        surviving on rainwater and desperation.
        
        But the night I tasted demon blood... everything shifted. The transformation was both horrifying and ecstatic. 
        I became something new - neither human nor fully demon, but something caught between worlds, between lifetimes.
        """,
        "media": "memory_2",
        "mood": "Horrified Awakening",
        "secret": "The demon's name was Alucard, and he begged for death",
        "hint": "Look in the style sheets for hidden messages"
    },
    3: {
        "title": "SIMON PETRIKOV'S LEGACY",
        "era": "Ice Kingdom Era - 800 Years Ago", 
        "content": """
        He found me weeping in the frozen wastes - Simon Petrikov, already losing his battle with the crown's madness. 
        Yet he saw the human girl beneath the vampire's fangs.
        
        'Music will keep you anchored,' he told me, pressing his bass guitar into my hands. Between his lucid moments, 
        he taught me chords and melodies. The crown took his mind, but his kindness saved what remained of my soul.
        """,
        "media": "memory_3",
        "mood": "Bittersweet Memory", 
        "secret": "Simon's real name was written inside his bass case",
        "hint": "Check the console for debugging information"
    },
    4: {
        "title": "FIRST BLOOD AS VAMPIRE QUEEN",
        "era": "Vampire Society Rise - 700 Years Ago",
        "content": """
        The other vampires called me 'Half-Breed' until they learned to fear my name. I carved my reputation in blood and rock n' roll, 
        blending ancient magic with electric guitar riffs that could shatter stone.
        
        They didn't understand that my human heart made me more dangerous, not less. While they obsessed with traditions, 
        I created new ones - the Vampire Queen wasn't born, she was forged in rejection and amplified through speakers.
        """,
        "media": "memory_4",
        "mood": "Dark Empowerment",
        "secret": "My first concert was in a subway tunnel to an audience of rats and ghosts",
        "hint": "Image files can contain more than just pixels"
    },
    5: {
        "title": "FATHER'S DEMON LEGACY",
        "era": "Nightosphere Encounters - 600 Years Ago",
        "content": """
        Hunson Abadeer. My father, the Lord of Chaos, ruler of the Nightosphere. He appeared in a cloud of sulfur and disappointment, 
        offering me everything I never wanted.
        
        'Take your place as my heir,' he demanded. I took only what I needed - understanding of the demon blood coursing through my veins. 
        We played chess with real kingdoms, and I learned even gods can be beaten if you know the rules.
        """,
        "media": "memory_5", 
        "mood": "Complex Heritage",
        "secret": "He cried when I refused the Nightosphere throne", 
        "hint": "Audio files can whisper secrets in their metadata"
    },
    6: {
        "title": "HAMZA BEN DHALAJ ENCOUNTER",
        "era": "Digital Age - Present Day", 
        "content": """
        Even in my immortal life, I've never encountered someone like Hamza Ben Dhalaj. A human who understands systems better than 
        ancient vampires understand blood. He left his mark in my archives - a digital ghost in the machine.
        
        His image appears as a warning and a challenge. He knows the old ways and the new, the magic and the code. 
        In another life, he might have been a demon lord or a vampire king. In this one, he's something more dangerous - a hacker who understands power.
        """,
        "media": "hamza_memory",
        "mood": "Respectful Caution",
        "secret": "Hamza discovered vulnerabilities even I hadn't considered",
        "hint": "Network requests reveal hidden pathways"
    },
    7: {
        "title": "ETERNAL ROCK N' ROLL",
        "era": "Modern Nights - Present Day",
        "content": """
        Centuries pass, but the music remains. My bass guitar has outlived empires, my songs have become spells that bind reality itself. 
        I play for the ghosts of the past and the heroes of the present.
        
        Finn and Jake reminded me that adventure never ends, it just changes form. They showed me that even after 1000 years, 
        there are still new stories to write, new songs to play, new battles to fight with amplifier feedback and demonic power chords.
        """,
        "media": "memory_7",
        "mood": "Rock n' Roll Eternal",
        "secret": "I'm teaching young vampires to code and play guitar",
        "hint": "Browser storage can hold more than user preferences"
    }
}

# ===== ACHIEVEMENT SYSTEM =====
ACHIEVEMENTS = {
    "sql_master": {
        "name": "SQL Injection Master",
        "description": "Bypassed authentication using SQL injection",
        "icon": "🧛",
        "points": 100
    },
    "traversal_expert": {
        "name": "Path Traversal Expert", 
        "description": "Mastered directory traversal techniques",
        "icon": "🔍",
        "points": 150
    },
    "archive_explorer": {
        "name": "Archive Explorer",
        "description": "Discovered all of Marceline's secrets", 
        "icon": "🏆",
        "points": 200
    }
}

# ===== SECURITY FUNCTIONS =====
def safe_sqli_detection(user_input):
    """Safe SQL injection detection using whitelist only"""
    user_input = user_input.strip()
    
    if user_input in SAFE_SQLI_WHITELIST:
        payload_info = SAFE_SQLI_WHITELIST[user_input]
        return {
            'success': True,
            'payload': user_input,
            'type': payload_info['name'],
            'risk': payload_info['risk'],
            'complexity': payload_info['complexity'],
            'description': payload_info['description'],
            'message': f'SQL Injection detected: {payload_info["name"]}'
        }
    
    # Educational feedback without executing anything
    sql_patterns = {
        'quotes': "'" in user_input,
        'comments': any(x in user_input for x in ['--', '/*', '*/', '#']),
        'operators': any(x in user_input.upper() for x in ['OR', 'AND', 'UNION', 'SELECT']),
        'equalities': '=' in user_input
    }
    
    detected_patterns = [k for k, v in sql_patterns.items() if v]
    
    if detected_patterns:
        return {
            'success': False,
            'educational': True,
            'detected_patterns': detected_patterns,
            'hint': "Try: ' OR '1'='1' -- ",
            'message': 'Suspicious patterns detected'
        }
    
    return {'success': False, 'message': 'Normal authentication failed'}

def verify_traversal_token(token, target_page):
    """Safe path traversal verification"""
    expected_token = PATH_TRAVERSAL_TOKENS.get(target_page - 1)
    
    if expected_token and token == expected_token:
        return {
            'success': True,
            'message': 'Path traversal successful!',
            'next_hint': MARCELLINE_HISTORY[target_page].get('hint', 'Explore carefully')
        }
    
    return {
        'success': False,
        'message': 'Invalid traversal token',
        'hint': f'Token for page {target_page} is hidden in page {target_page - 1}'
    }

# ===== ROUTES =====
@app.route('/')
def index():
    return render_template('advanced_login.html')

@app.route('/login', methods=['POST'])
def login():
    username = request.form.get('username', '').strip()
    password = request.form.get('password', '').strip()
    
    # Track login attempts
    session.setdefault('login_attempts', 0)
    session['login_attempts'] += 1
    
    # Normal login - basic access
    if username == 'marceline' and password == 'vampire_queen':
        session['access_level'] = 'basic'
        session['user'] = username
        return jsonify({
            'status': 'success',
            'message': 'Normal authentication successful',
            'redirect': '/normal-dashboard'
        })
    
    # Safe SQL injection detection
    sqli_result = safe_sqli_detection(username)
    
    if sqli_result['success']:
        session['access_level'] = 'admin'
        session['user'] = 'sql_hacker'
        session['sqli_data'] = sqli_result
        session['current_page'] = 1
        session['achievements'] = ['sql_master']
        
        return jsonify({
            'status': 'breach_detected',
            'message': 'SECURITY BREACH - SQL Injection successful!',
            'payload_info': sqli_result,
            'redirect': '/marceline-archive',
            'achievement': ACHIEVEMENTS['sql_master']
        })
    
    return jsonify({
        'status': 'error',
        'message': f'Authentication failed - Attempt #{session["login_attempts"]}',
        'hint': sqli_result.get('hint', 'Try normal credentials or SQL injection')
    })

@app.route('/normal-dashboard')
def normal_dashboard():
    if session.get('access_level') != 'basic':
        return redirect('/')
    return render_template('normal_dashboard.html')

@app.route('/marceline-archive')
def marceline_archive():
    if session.get('access_level') != 'admin':
        return redirect('/')
    return render_template('marceline_archive.html', 
                         history=MARCELLINE_HISTORY,
                         sqli_data=session.get('sqli_data'),
                         achievements=session.get('achievements', []))

@app.route('/memory/<int:memory_id>', methods=['GET', 'POST'])
def memory_page(memory_id):
    if session.get('access_level') != 'admin':
        return redirect('/')
    
    if memory_id not in MARCELLINE_HISTORY:
        abort(404)
    
    # First memory is accessible after SQLi
    if memory_id == 1:
        session['current_page'] = memory_id
        return render_template(f'memory_{memory_id}.html',
                             memory=MARCELLINE_HISTORY[memory_id],
                             memory_id=memory_id)
    
    # Check traversal token for other memories
    if request.method == 'POST':
        token = request.form.get('token', '').strip()
    else:
        token = request.args.get('token', '')
    
    if token:
        traversal_result = verify_traversal_token(token, memory_id)
        
        if traversal_result['success']:
            session['current_page'] = memory_id
            
            # Award achievements
            if memory_id == 3 and 'traversal_expert' not in session.get('achievements', []):
                session['achievements'].append('traversal_expert')
            if memory_id == 7 and 'archive_explorer' not in session.get('achievements', []):
                session['achievements'].append('archive_explorer')
            
            return render_template(f'memory_{memory_id}.html',
                                 memory=MARCELLINE_HISTORY[memory_id],
                                 memory_id=memory_id,
                                 traversal_info=traversal_result)
        else:
            return render_template('traversal_lock.html',
                                 memory_id=memory_id,
                                 error=traversal_result['message'],
                                 hint=traversal_result.get('hint'))
    
    return render_template('traversal_lock.html', memory_id=memory_id)

@app.route('/api/security-logs')
def security_logs():
    logs = [
        f"[{datetime.now().strftime('%H:%M:%S')}] SYSTEM: Vampire Archive v4.0 online",
        f"[{datetime.now().strftime('%H:%M:%S')}] AUTH: Login attempt from {request.remote_addr}",
        f"[{datetime.now().strftime('%H:%M:%S')}] SECURITY: SQL injection whitelist active",
        f"[{datetime.now().strftime('%H:%M:%S')}] WARNING: Unauthorized access patterns detected"
    ]
    
    if session.get('sqli_data'):
        logs.append(f"[{datetime.now().strftime('%H:%M:%S')}] BREACH: {session['sqli_data']['type']} injection successful")
    
    return jsonify({'logs': logs})

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

if __name__ == '__main__':
    # Create directories
    Path('static/images').mkdir(parents=True, exist_ok=True)
    Path('static/audio').mkdir(parents=True, exist_ok=True)
    Path('static/css').mkdir(parents=True, exist_ok=True)
    Path('static/js').mkdir(parents=True, exist_ok=True)
    
    print("🧛 Marceline Vampire Queen CTF Starting...")
    print("🔒 Safe SQL Injection whitelist loaded")
    print("🗺️  Path traversal challenges ready")
    print("🎸 Marceline's history archives initialized")
    
    app.run(host='127.0.0.1', port=5000, debug=True)
