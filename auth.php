<?php
session_start();

// Database configuration
$db_host = 'localhost';
$db_name = 'sales_data';
$db_user = 'fit2run';
$db_pass = 'Fit2Run1!';

// Connect to database
function getDBConnection() {
    global $db_host, $db_name, $db_user, $db_pass;
    try {
        $pdo = new PDO("mysql:host=$db_host;dbname=$db_name", $db_user, $db_pass);
        $pdo->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);
        return $pdo;
    } catch(PDOException $e) {
        error_log("Database connection failed: " . $e->getMessage());
        return null;
    }
}

// Check if user is logged in
function isLoggedIn() {
    return isset($_SESSION['user_id']) && isset($_SESSION['username']);
}

// Verify user credentials
function verifyLogin($username, $password) {
    $pdo = getDBConnection();
    if (!$pdo) return false;
    
    try {
        // Find user by username or email
        $stmt = $pdo->prepare("SELECT id, name, email, password_hash, is_admin FROM users WHERE name = ? OR email = ?");
        $stmt->execute([$username, $username]);
        $user = $stmt->fetch(PDO::FETCH_ASSOC);
        
        if ($user && password_verify($password, $user['password_hash'])) {
            // Set session variables
            $_SESSION['user_id'] = $user['id'];
            $_SESSION['username'] = $user['name'];
            $_SESSION['email'] = $user['email'];
            $_SESSION['is_admin'] = $user['is_admin'];
            $_SESSION['login_time'] = time();
            return true;
        }
    } catch(PDOException $e) {
        error_log("Login verification failed: " . $e->getMessage());
    }
    
    return false;
}

// Logout function
function logout() {
    session_destroy();
    session_start();
}

// Check session timeout (24 hours)
function checkSessionTimeout() {
    if (isset($_SESSION['login_time'])) {
        if (time() - $_SESSION['login_time'] > 86400) { // 24 hours
            logout();
            return false;
        }
    }
    return true;
}

// Protect page - redirect to login if not authenticated
function requireAuth() {
    if (!isLoggedIn() || !checkSessionTimeout()) {
        header('Location: login.php');
        exit();
    }
}
?>