<?php
// Serve the ticker data JSON file with proper headers
header('Content-Type: application/json');
header('Access-Control-Allow-Origin: *');
header('Cache-Control: no-cache, no-store, must-revalidate');
header('Pragma: no-cache');
header('Expires: 0');

// Read and output the JSON file
$json_file = __DIR__ . '/data.json';
if (file_exists($json_file)) {
    readfile($json_file);
} else {
    echo json_encode(['success' => false, 'error' => 'Data file not found']);
}
?>