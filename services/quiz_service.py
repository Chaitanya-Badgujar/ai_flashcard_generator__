import json
import random
from datetime import datetime
from extensions import db
from models import QuizQuestion, QuizMatch, UserQuizStats, User

def seed_quiz_questions():
    """
    Seeds a verified collection of multiple choice technical questions for Multiplayer Quiz Battle.
    """
    if QuizQuestion.query.count() >= 35:
        return

    questions_data = [
        # --- Python & Programming ---
        {
            "question": "Which built-in Python data structure is immutable and ordered?",
            "option_a": "List",
            "option_b": "Tuple",
            "option_c": "Set",
            "option_d": "Dictionary",
            "correct": "B",
            "explanation": "A tuple is ordered and immutable; once created, its elements cannot be reassigned or modified.",
            "category": "Python",
            "difficulty": "Easy"
        },
        {
            "question": "What is the time complexity of looking up a key in an average Python dictionary?",
            "option_a": "O(1)",
            "option_b": "O(log n)",
            "option_c": "O(n)",
            "option_d": "O(n log n)",
            "correct": "A",
            "explanation": "Python dictionaries use hash tables, providing average O(1) time complexity for key lookups.",
            "category": "Python",
            "difficulty": "Easy"
        },
        {
            "question": "In Python, which keyword is used to create an anonymous inline function?",
            "option_a": "def",
            "option_b": "func",
            "option_c": "lambda",
            "option_d": "inline",
            "correct": "C",
            "explanation": "The 'lambda' keyword creates small, anonymous inline functions in Python.",
            "category": "Python",
            "difficulty": "Easy"
        },
        {
            "question": "What will `bool([])` evaluate to in Python?",
            "option_a": "True",
            "option_b": "False",
            "option_c": "None",
            "option_d": "TypeError",
            "correct": "B",
            "explanation": "Empty collections (lists, tuples, dicts, strings) evaluate to False in a boolean context.",
            "category": "Python",
            "difficulty": "Easy"
        },
        {
            "question": "Which Python decorator is used to define a method that belongs to the class rather than an instance?",
            "option_a": "@staticmethod",
            "option_b": "@classmethod",
            "option_c": "@property",
            "option_d": "@instance",
            "correct": "B",
            "explanation": "@classmethod receives the class (cls) as its first implicit parameter instead of the instance (self).",
            "category": "Python",
            "difficulty": "Medium"
        },

        # --- Data Structures & Algorithms ---
        {
            "question": "Which data structure operates on a Last-In, First-Out (LIFO) principle?",
            "option_a": "Queue",
            "option_b": "Stack",
            "option_c": "Linked List",
            "option_d": "Binary Tree",
            "correct": "B",
            "explanation": "A Stack pushes and pops items according to the Last-In, First-Out (LIFO) order.",
            "category": "Data Structures",
            "difficulty": "Easy"
        },
        {
            "question": "What is the worst-case time complexity of standard Quicksort with poor pivot selection?",
            "option_a": "O(n)",
            "option_b": "O(n log n)",
            "option_c": "O(n^2)",
            "option_d": "O(2^n)",
            "correct": "C",
            "explanation": "If the selected pivot is repeatedly the extreme element (e.g. sorted array without random pivots), Quicksort degrades to O(n^2).",
            "category": "Algorithms",
            "difficulty": "Medium"
        },
        {
            "question": "Which algorithm is optimal for finding the shortest path on a weighted graph with non-negative edge weights?",
            "option_a": "Dijkstra's Algorithm",
            "option_b": "Depth-First Search",
            "option_c": "Kruskal's Algorithm",
            "option_d": "Floyd-Warshall (single source)",
            "correct": "A",
            "explanation": "Dijkstra's algorithm efficiently computes single-source shortest paths on graphs with non-negative weights.",
            "category": "Algorithms",
            "difficulty": "Medium"
        },
        {
            "question": "What is the height of a balanced binary search tree containing N elements?",
            "option_a": "O(1)",
            "option_b": "O(log n)",
            "option_c": "O(n)",
            "option_d": "O(n^2)",
            "correct": "B",
            "explanation": "A self-balancing binary search tree (like AVL or Red-Black) maintains a height of O(log n).",
            "category": "Data Structures",
            "difficulty": "Medium"
        },
        {
            "question": "Which traversal of a Binary Search Tree (BST) visits nodes in strictly ascending numerical order?",
            "option_a": "Pre-order",
            "option_b": "In-order",
            "option_c": "Post-order",
            "option_d": "Level-order",
            "correct": "B",
            "explanation": "An In-order traversal visits left subtree, current node, then right subtree, yielding sorted order in a BST.",
            "category": "Data Structures",
            "difficulty": "Medium"
        },

        # --- Computer Networks ---
        {
            "question": "Which transport layer protocol provides connection-oriented, reliable, and in-order byte stream delivery?",
            "option_a": "UDP",
            "option_b": "TCP",
            "option_c": "IP",
            "option_d": "ICMP",
            "correct": "B",
            "explanation": "TCP (Transmission Control Protocol) establishes a connection and guarantees packet ordering and reliability through acknowledgments.",
            "category": "Computer Networks",
            "difficulty": "Easy"
        },
        {
            "question": "What is the standard port number for secure HTTPS web traffic?",
            "option_a": "80",
            "option_b": "8080",
            "option_c": "443",
            "option_d": "22",
            "correct": "C",
            "explanation": "Port 443 is the standard IANA port assigned for TLS/HTTPS traffic; port 80 is unencrypted HTTP.",
            "category": "Computer Networks",
            "difficulty": "Easy"
        },
        {
            "question": "Which network protocol translates human-readable domain names (e.g. google.com) into numerical IP addresses?",
            "option_a": "DHCP",
            "option_b": "DNS",
            "option_c": "ARP",
            "option_d": "FTP",
            "correct": "B",
            "explanation": "Domain Name System (DNS) acts as the phonebook of the Internet, resolving domain names to IP addresses.",
            "category": "Computer Networks",
            "difficulty": "Easy"
        },
        {
            "question": "At which layer of the OSI model does a standard network router primarily operate?",
            "option_a": "Layer 1 - Physical",
            "option_b": "Layer 2 - Data Link",
            "option_c": "Layer 3 - Network",
            "option_d": "Layer 4 - Transport",
            "correct": "C",
            "explanation": "Routers operate at Layer 3 (Network Layer), inspecting IP addresses to route packets across subnets.",
            "category": "Computer Networks",
            "difficulty": "Medium"
        },
        {
            "question": "What is the size of an IPv6 address in bits?",
            "option_a": "32 bits",
            "option_b": "64 bits",
            "option_c": "128 bits",
            "option_d": "256 bits",
            "correct": "C",
            "explanation": "IPv4 uses 32-bit addresses (approx 4.3 billion), while IPv6 expands the address space to 128 bits.",
            "category": "Computer Networks",
            "difficulty": "Medium"
        },

        # --- Operating Systems ---
        {
            "question": "What is the term for a situation where two or more processes are unable to proceed because each is waiting for the other to release a resource?",
            "option_a": "Starvation",
            "option_b": "Deadlock",
            "option_c": "Thrashing",
            "option_d": "Race Condition",
            "correct": "B",
            "explanation": "Deadlock occurs when processes hold resources while waiting for other resources held by other waiting processes.",
            "category": "Operating Systems",
            "difficulty": "Easy"
        },
        {
            "question": "Which CPU scheduling algorithm gives each process a small fixed unit of CPU time called a quantum?",
            "option_a": "First-Come, First-Served (FCFS)",
            "option_b": "Shortest Job Next (SJN)",
            "option_c": "Round Robin (RR)",
            "option_d": "Priority Scheduling",
            "correct": "C",
            "explanation": "Round Robin assigns a time quantum to each runnable process in cyclic order.",
            "category": "Operating Systems",
            "difficulty": "Easy"
        },
        {
            "question": "What is the main purpose of the Translation Lookaside Buffer (TLB) in virtual memory?",
            "option_a": "Cache page table address translations",
            "option_b": "Store disk swap pages",
            "option_c": "Schedule kernel threads",
            "option_d": "Encrypt RAM data",
            "correct": "A",
            "explanation": "The TLB is a high-speed hardware cache used by the MMU to store recent virtual-to-physical address mappings.",
            "category": "Operating Systems",
            "difficulty": "Hard"
        },
        {
            "question": "What happens during a context switch in an operating system?",
            "option_a": "RAM is formatted to disk",
            "option_b": "CPU saves current process state and loads next process state",
            "option_c": "Compiler optimizes bytecode",
            "option_d": "DNS cache is flushed",
            "correct": "B",
            "explanation": "A context switch stores the register state and program counter of the running task and restores those of another task.",
            "category": "Operating Systems",
            "difficulty": "Medium"
        },
        {
            "question": "What system call is used in Unix-like systems to create an exact duplicate child process?",
            "option_a": "exec()",
            "option_b": "fork()",
            "option_c": "clone()",
            "option_d": "spawn()",
            "correct": "B",
            "explanation": "fork() creates a new process by duplicating the calling process's address space and file descriptors.",
            "category": "Operating Systems",
            "difficulty": "Medium"
        },

        # --- DBMS & SQL ---
        {
            "question": "Which SQL command is used to remove a table structure and all its data permanently from the database?",
            "option_a": "DELETE TABLE",
            "option_b": "REMOVE TABLE",
            "option_c": "DROP TABLE",
            "option_d": "TRUNCATE TABLE",
            "correct": "C",
            "explanation": "DROP TABLE deletes the schema, indexes, constraints, and data entirely.",
            "category": "DBMS",
            "difficulty": "Easy"
        },
        {
            "question": "What property of database transactions ensures that either all operations succeed or none take effect?",
            "option_a": "Atomicity",
            "option_b": "Consistency",
            "option_c": "Isolation",
            "option_d": "Durability",
            "correct": "A",
            "explanation": "Atomicity (the 'A' in ACID) guarantees all-or-nothing transaction execution.",
            "category": "DBMS",
            "difficulty": "Easy"
        },
        {
            "question": "Which SQL clause is used to filter groups created by a GROUP BY statement?",
            "option_a": "WHERE",
            "option_b": "HAVING",
            "option_c": "FILTER",
            "option_d": "ORDER BY",
            "correct": "B",
            "explanation": "WHERE filters individual rows before aggregation; HAVING filters aggregated groups.",
            "category": "DBMS",
            "difficulty": "Medium"
        },
        {
            "question": "What type of JOIN returns all records from the left table, and matching records from the right table?",
            "option_a": "INNER JOIN",
            "option_b": "LEFT OUTER JOIN",
            "option_c": "FULL OUTER JOIN",
            "option_d": "CROSS JOIN",
            "correct": "B",
            "explanation": "LEFT JOIN returns all rows from the left table and NULLs for unmatched rows from the right table.",
            "category": "DBMS",
            "difficulty": "Easy"
        },
        {
            "question": "What data structure is most commonly used by relational database engines for table indices?",
            "option_a": "Linked List",
            "option_b": "B-Tree / B+ Tree",
            "option_c": "Binary Max Heap",
            "option_d": "Graph",
            "correct": "B",
            "explanation": "B+ Trees maintain balanced logarithmic search times and optimize block storage access for range queries.",
            "category": "DBMS",
            "difficulty": "Medium"
        },

        # --- Web Development ---
        {
            "question": "Which HTTP method is designated as idempotent and used specifically to retrieve resources without modifying them?",
            "option_a": "POST",
            "option_b": "GET",
            "option_c": "PATCH",
            "option_d": "CONNECT",
            "correct": "B",
            "explanation": "GET requests retrieve data and should not produce side effects on the server.",
            "category": "Web Development",
            "difficulty": "Easy"
        },
        {
            "question": "In modern web browsers, which protocol allows full-duplex, persistent, real-time bi-directional communication over a single TCP socket?",
            "option_a": "HTTP Polling",
            "option_b": "WebSocket",
            "option_c": "FTP",
            "option_d": "SMTP",
            "correct": "B",
            "explanation": "WebSocket provides bi-directional, full-duplex communication channels over a single persistent TCP connection.",
            "category": "Web Development",
            "difficulty": "Easy"
        },
        {
            "question": "What HTTP status code represents '401 Unauthorized'?",
            "option_a": "Authentication is required or has failed",
            "option_b": "Server cannot find the requested resource",
            "option_c": "Server encountered an unexpected condition",
            "option_d": "The resource has moved permanently",
            "correct": "A",
            "explanation": "401 indicates that the request lacks valid authentication credentials for the target resource.",
            "category": "Web Development",
            "difficulty": "Easy"
        },
        {
            "question": "What is the primary defense against Cross-Site Request Forgery (CSRF) in web forms?",
            "option_a": "HTTPS encryption",
            "option_b": "Cryptographic CSRF synchronization tokens",
            "option_c": "Hiding input fields with CSS",
            "option_d": "Using base64 encoding",
            "correct": "B",
            "explanation": "Unique, unpredictable CSRF tokens validated per session prevent unauthorized state-changing requests.",
            "category": "Web Development",
            "difficulty": "Medium"
        },
        {
            "question": "Which CSS property is required to enable 3D perspective transforms on child elements?",
            "option_a": "display: flex",
            "option_b": "perspective",
            "option_c": "z-index",
            "option_d": "position: fixed",
            "correct": "B",
            "explanation": "The 'perspective' property determines the distance between the z=0 plane and the user to give 3D depth.",
            "category": "Web Development",
            "difficulty": "Medium"
        },

        # --- Artificial Intelligence & Machine Learning ---
        {
            "question": "Which deep learning neural network architecture is the foundation for modern Large Language Models (LLMs) like GPT and Gemini?",
            "option_a": "Convolutional Neural Network (CNN)",
            "option_b": "Transformer (Self-Attention)",
            "option_c": "Recurrent Neural Network (RNN)",
            "option_d": "Multilayer Perceptron (MLP)",
            "correct": "B",
            "explanation": "The Transformer architecture, introduced in 'Attention Is All You Need' (2017), powers modern LLMs.",
            "category": "Artificial Intelligence",
            "difficulty": "Medium"
        },
        {
            "question": "In machine learning classification, what metric measures the proportion of true positive predictions among all positive predictions made?",
            "option_a": "Recall",
            "option_b": "Precision",
            "option_c": "Accuracy",
            "option_d": "F1-Score",
            "correct": "B",
            "explanation": "Precision = True Positives / (True Positives + False Positives).",
            "category": "Artificial Intelligence",
            "difficulty": "Medium"
        },
        {
            "question": "What phenomenon occurs when a machine learning model fits training data too closely and performs poorly on unseen test data?",
            "option_a": "Underfitting",
            "option_b": "Overfitting",
            "option_c": "Gradient Descent",
            "option_d": "Quantization",
            "correct": "B",
            "explanation": "Overfitting happens when a model memorizes noise in the training set rather than learning general patterns.",
            "category": "Artificial Intelligence",
            "difficulty": "Easy"
        },
        {
            "question": "Which activation function outputs values strictly between 0 and 1, often used in binary logistic classification?",
            "option_a": "ReLU",
            "option_b": "Sigmoid",
            "option_c": "Leaky ReLU",
            "option_d": "Step Function",
            "correct": "B",
            "explanation": "The Sigmoid function maps any real-valued number into the range (0, 1).",
            "category": "Artificial Intelligence",
            "difficulty": "Easy"
        },

        # --- General Tech & Logic ---
        {
            "question": "How many bits are in a single standard Byte?",
            "option_a": "4",
            "option_b": "8",
            "option_c": "16",
            "option_d": "32",
            "correct": "B",
            "explanation": "A standard byte consists of 8 contiguous bits.",
            "category": "General Tech",
            "difficulty": "Easy"
        },
        {
            "question": "What does RAID stand for in computer storage?",
            "option_a": "Redundant Array of Independent Disks",
            "option_b": "Rapid Access Internal Drive",
            "option_c": "Random Allocation of Integrated Devices",
            "option_d": "Remote Automated Internet Database",
            "correct": "A",
            "explanation": "RAID stands for Redundant Array of Independent Disks, combining physical drives for data redundancy or speed.",
            "category": "Computer Architecture",
            "difficulty": "Medium"
        },
        {
            "question": "In boolean algebra, what does De Morgan's Law state for NOT (A AND B)?",
            "option_a": "(NOT A) AND (NOT B)",
            "option_b": "(NOT A) OR (NOT B)",
            "option_c": "A OR B",
            "option_d": "NOT (A OR B)",
            "correct": "B",
            "explanation": "De Morgan's first theorem states: ~(A & B) == (~A) | (~B).",
            "category": "Logic",
            "difficulty": "Medium"
        },
        {
            "question": "Which sorting algorithm achieves O(n log n) worst-case time complexity while maintaining stable sorting?",
            "option_a": "Quicksort",
            "option_b": "Heapsort",
            "option_c": "Merge Sort",
            "option_d": "Selection Sort",
            "correct": "C",
            "explanation": "Merge Sort guarantees O(n log n) worst-case performance and is stable (preserves relative order of equal keys).",
            "category": "Algorithms",
            "difficulty": "Medium"
        }
    ]

    for q in questions_data:
        existing = QuizQuestion.query.filter_by(question_text=q["question"]).first()
        if not existing:
            new_q = QuizQuestion(
                question_text=q["question"],
                option_a=q["option_a"],
                option_b=q["option_b"],
                option_c=q["option_c"],
                option_d=q["option_d"],
                correct_option=q["correct"],
                explanation=q["explanation"],
                category=q["category"],
                difficulty=q["difficulty"]
            )
            db.session.add(new_q)

    db.session.commit()

def get_match_questions(count=10, category='Mixed', difficulty='Mixed'):
    """
    Fetches `count` questions randomly from the database for a new match.
    """
    query = QuizQuestion.query.filter_by(is_active=True)
    if category and category != 'Mixed':
        query = query.filter_by(category=category)
    if difficulty and difficulty != 'Mixed':
        query = query.filter_by(difficulty=difficulty)

    questions = query.all()
    if len(questions) < count:
        # Fallback to any active questions
        questions = QuizQuestion.query.filter_by(is_active=True).all()

    if not questions:
        seed_quiz_questions()
        questions = QuizQuestion.query.filter_by(is_active=True).all()

    selected = random.sample(questions, min(count, len(questions)))
    return selected

def determine_winner(player1_correct, player1_time, player2_correct, player2_time, precision=0.1):
    """
    DETERMINES THE WINNER ACCORDING TO STRICT PROJECT RULES:
    PRIMARY RULE:
      The player with the higher number of correct answers wins.
    TIE-BREAKER:
      If both have the same correct answers, the player with lower total elapsed time wins.
    DRAW:
      If correct answers are equal AND elapsed times are equal within precision.
    Returns: 'player_1', 'player_2', or 'draw'
    """
    if player1_correct > player2_correct:
        return 'player_1'
    elif player2_correct > player1_correct:
        return 'player_2'
    else:
        # Tie-breaker by elapsed time
        time_diff = abs(player1_time - player2_time)
        if time_diff < precision:
            return 'draw'
        elif player1_time < player2_time:
            return 'player_1'
        else:
            return 'player_2'

def record_completed_match(match_data):
    """
    Persists the finished match into the database and updates UserQuizStats for authenticated players.
    """
    p1 = match_data['players']['player_1']
    p2 = match_data['players']['player_2']
    winner_slot = match_data.get('winner_slot') # 'player_1', 'player_2', or 'draw'

    p1_name = p1['name']
    p2_name = p2['name']
    p1_id = p1.get('user_id')
    p2_id = p2.get('user_id')

    if winner_slot == 'player_1':
        winner_name = p1_name
        winner_id = p1_id
    elif winner_slot == 'player_2':
        winner_name = p2_name
        winner_id = p2_id
    else:
        winner_name = "Draw"
        winner_id = None

    # Check if match already saved
    existing = QuizMatch.query.filter_by(room_code=match_data['room_code']).first()
    if existing:
        return existing

    match = QuizMatch(
        room_code=match_data['room_code'],
        player1_id=p1_id,
        player2_id=p2_id,
        player1_name=p1_name,
        player2_name=p2_name,
        player1_correct=p1['score'],
        player2_correct=p2['score'],
        player1_total_time=round(p1.get('total_time', 0.0), 2),
        player2_total_time=round(p2.get('total_time', 0.0), 2),
        winner_id=winner_id,
        winner_name=winner_name,
        status='completed',
        num_questions=len(match_data.get('questions', [])),
        category=match_data.get('category', 'Mixed'),
        questions_summary=json.dumps(match_data.get('review_summary', []))
    )
    db.session.add(match)

    # Update UserQuizStats for authenticated players
    def update_player_stats(uid, is_winner, is_draw, correct_count, total_q):
        if not uid:
            return
        stats = UserQuizStats.query.filter_by(user_id=uid).first()
        if not stats:
            stats = UserQuizStats(
                user_id=uid,
                matches_played=0,
                matches_won=0,
                matches_lost=0,
                matches_drawn=0,
                total_correct=0,
                total_questions=0
            )
            db.session.add(stats)

        stats.matches_played += 1
        stats.total_correct += correct_count
        stats.total_questions += total_q

        if is_draw:
            stats.matches_drawn += 1
        elif is_winner:
            stats.matches_won += 1
        else:
            stats.matches_lost += 1

    tot_q = len(match_data.get('questions', []))
    if p1_id:
        update_player_stats(p1_id, winner_slot == 'player_1', winner_slot == 'draw', p1['score'], tot_q)
    if p2_id:
        update_player_stats(p2_id, winner_slot == 'player_2', winner_slot == 'draw', p2['score'], tot_q)

    db.session.commit()
    return match

def get_user_quiz_stats(user_id):
    """
    Returns player statistics and recent match history for an authenticated user.
    """
    stats = UserQuizStats.query.filter_by(user_id=user_id).first()
    recent_matches = QuizMatch.query.filter(
        (QuizMatch.player1_id == user_id) | (QuizMatch.player2_id == user_id)
    ).order_by(QuizMatch.completed_at.desc()).limit(10).all()

    if not stats:
        return {
            'matches_played': 0,
            'matches_won': 0,
            'matches_lost': 0,
            'matches_drawn': 0,
            'win_rate': 0.0,
            'total_correct': 0,
            'total_questions': 0,
            'accuracy': 0.0,
            'recent_matches': recent_matches
        }

    win_rate = round((stats.matches_won / stats.matches_played) * 100, 1) if stats.matches_played > 0 else 0.0
    accuracy = round((stats.total_correct / stats.total_questions) * 100, 1) if stats.total_questions > 0 else 0.0

    return {
        'matches_played': stats.matches_played,
        'matches_won': stats.matches_won,
        'matches_lost': stats.matches_lost,
        'matches_drawn': stats.matches_drawn,
        'win_rate': win_rate,
        'total_correct': stats.total_correct,
        'total_questions': stats.total_questions,
        'accuracy': accuracy,
        'recent_matches': recent_matches
    }

def get_quiz_leaderboard(limit=10):
    """
    Returns top multiplayer quiz players ranked by wins and win rate.
    """
    stats_list = db.session.query(UserQuizStats, User)\
        .join(User, UserQuizStats.user_id == User.id)\
        .filter(UserQuizStats.matches_played > 0)\
        .order_by(UserQuizStats.matches_won.desc(), UserQuizStats.total_correct.desc())\
        .limit(limit)\
        .all()

    leaderboard = []
    for rank, (stats, user) in enumerate(stats_list, 1):
        win_rate = round((stats.matches_won / stats.matches_played) * 100, 1) if stats.matches_played > 0 else 0.0
        accuracy = round((stats.total_correct / stats.total_questions) * 100, 1) if stats.total_questions > 0 else 0.0
        leaderboard.append({
            'rank': rank,
            'user_name': user.name,
            'matches_played': stats.matches_played,
            'matches_won': stats.matches_won,
            'win_rate': win_rate,
            'accuracy': accuracy
        })

    return leaderboard
