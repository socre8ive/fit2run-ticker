<?php
header('Content-Type: application/json');
header('Access-Control-Allow-Origin: *');
header('Access-Control-Allow-Methods: GET');
header('Access-Control-Allow-Headers: Content-Type');

try {
    // Database connection
    $pdo = new PDO(
        "mysql:host=localhost;dbname=sales_data",
        "fit2run",
        "Fit2Run1!",
        [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]
    );
    
    $today = date('Y-m-d');
    
    // Get today's sales by store
    $stmt = $pdo->prepare("
        SELECT 
            location,
            COUNT(*) as total_orders,
            SUM(total) as total_sales
        FROM shopify_orders 
        WHERE DATE(created_at) = ?
            AND location IS NOT NULL
            AND location != ''
            AND total IS NOT NULL
        GROUP BY location
        ORDER BY total_sales DESC
    ");
    $stmt->execute([$today]);
    $stores = $stmt->fetchAll(PDO::FETCH_ASSOC);
    
    // Get budget/forecast data
    $stmt = $pdo->prepare("
        SELECT 
            location_name,
            plan_2025 as daily_target
        FROM forecast_budget_readonly 
        WHERE forecast_date = CURDATE()
            AND plan_2025 IS NOT NULL
    ");
    $stmt->execute();
    $forecast_rows = $stmt->fetchAll(PDO::FETCH_ASSOC);
    
    // Build forecasts array
    $forecasts = [];
    foreach ($forecast_rows as $row) {
        $forecasts[strtoupper($row['location_name'])] = (float)$row['daily_target'];
    }
    
    // Format stores data
    $stores_list = [];
    foreach ($stores as $store) {
        $stores_list[] = [
            'store_name' => strtoupper($store['location']),
            'total_sales' => (float)$store['total_sales'],
            'total_orders' => (int)$store['total_orders']
        ];
    }
    
    $response = [
        'success' => true,
        'stores' => $stores_list,
        'forecasts' => $forecasts,
        'date' => $today,
        'timestamp' => date('c')
    ];
    
} catch (Exception $e) {
    $response = [
        'success' => false,
        'error' => $e->getMessage(),
        'timestamp' => date('c')
    ];
}

echo json_encode($response, JSON_PRETTY_PRINT);
?>