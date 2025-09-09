<?php
require_once 'auth.php';

// Require authentication
requireAuth();

// Get current user info
$username = $_SESSION['username'] ?? 'User';
$is_admin = $_SESSION['is_admin'] ?? false;
?>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>📈 Fit2Run Stock-Style Ticker</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            background: #ffffff;
            font-family: 'Courier New', monospace;
            overflow-x: hidden;
            margin: 0;
            padding: 0;
            min-height: 100vh;
        }
        
        .auth-header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 10px 20px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            height: 50px;
        }
        
        /* Landscape phone optimization */
        @media screen and (max-height: 500px) and (orientation: landscape) {
            .auth-header {
                padding: 5px 15px;
                height: 35px;
            }
            
            .user-info {
                font-size: 12px;
            }
            
            .logout-button {
                padding: 4px 12px;
                font-size: 12px;
            }
            
            .ticker-iframe {
                height: calc(100vh - 35px);
            }
        }
        
        /* Hide auth header on very small landscape screens */
        @media screen and (max-height: 400px) and (orientation: landscape) {
            .auth-header {
                display: none;
            }
            
            .ticker-iframe {
                height: 100vh;
            }
        }
        
        .user-info {
            display: flex;
            align-items: center;
            gap: 20px;
            font-size: 14px;
        }
        
        .username {
            font-weight: 600;
        }
        
        .admin-badge {
            background: rgba(255,255,255,0.2);
            padding: 2px 8px;
            border-radius: 12px;
            font-size: 12px;
        }
        
        .logout-button {
            background: rgba(255,255,255,0.2);
            color: white;
            border: 1px solid rgba(255,255,255,0.3);
            padding: 6px 16px;
            border-radius: 6px;
            cursor: pointer;
            text-decoration: none;
            font-size: 14px;
            transition: background 0.3s;
        }
        
        .logout-button:hover {
            background: rgba(255,255,255,0.3);
        }
        
        .ticker-iframe {
            width: 100%;
            height: calc(100vh - 50px);
            border: none;
        }
    </style>
</head>
<body>
    <div class="auth-header">
        <div class="user-info">
            <span>Welcome, <span class="username"><?php echo htmlspecialchars($username); ?></span></span>
            <?php if ($is_admin): ?>
                <span class="admin-badge">Admin</span>
            <?php endif; ?>
        </div>
        <a href="logout.php" class="logout-button">Logout</a>
    </div>
    
    <!-- Include the original ticker HTML -->
    <iframe src="stock-ticker.html" class="ticker-iframe"></iframe>
</body>
</html>