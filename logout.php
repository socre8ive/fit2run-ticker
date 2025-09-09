<?php
require_once 'auth.php';

// Destroy session and redirect to login
logout();
header('Location: login.php');
exit();
?>