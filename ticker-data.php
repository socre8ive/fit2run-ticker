<?php
header('Content-Type: application/json');
header('Access-Control-Allow-Origin: *');
header('Access-Control-Allow-Methods: GET');
header('Access-Control-Allow-Headers: Content-Type');

try {
    $pdo = new PDO("mysql:host=localhost;dbname=sales_data;charset=utf8mb4", "fit2run", "Fit2Run1!");
    $pdo->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);
    
    $today = date('Y-m-d');
    
    // Get store sales for today
    $storeQuery = "
        SELECT 
            fulfillment_location_name as store_name,
            COUNT(*) as total_orders,
            SUM(total) as total_sales
        FROM shopify_orders 
        WHERE DATE(created_at) = ?
            AND fulfillment_location_name IS NOT NULL
            AND fulfillment_location_name != 'ONLINE'
            AND fulfillment_location_name != ''
            AND fulfillment_location_name != 'null'
            AND total IS NOT NULL
            AND total > 0
        GROUP BY fulfillment_location_name
        ORDER BY total_sales DESC
    ";
    
    $stmt = $pdo->prepare($storeQuery);
    $stmt->execute([$today]);
    $stores = $stmt->fetchAll(PDO::FETCH_ASSOC);
    
    // If no data for today, try recent days
    if (empty($stores)) {
        for ($i = 1; $i <= 7; $i++) {
            $checkDate = date('Y-m-d', strtotime("-$i days"));
            $stmt->execute([$checkDate]);
            $stores = $stmt->fetchAll(PDO::FETCH_ASSOC);
            if (!empty($stores)) {
                break;
            }
        }
    }
    
    // Get forecast data
    $forecastQuery = "
        SELECT 
            location_name,
            AVG(plan_2025) as daily_target
        FROM forecast 
        WHERE MONTH(forecast_date) = MONTH(CURDATE()) 
            AND YEAR(forecast_date) = YEAR(CURDATE())
        GROUP BY location_name
    ";
    
    $stmt = $pdo->prepare($forecastQuery);
    $stmt->execute();
    $forecastData = $stmt->fetchAll(PDO::FETCH_ASSOC);
    
    // Format data
    $forecasts = [];
    foreach ($forecastData as $forecast) {
        $forecasts[strtoupper($forecast['location_name'])] = floatval($forecast['daily_target']);
    }
    
    $formattedStores = [];
    foreach ($stores as $store) {
        $formattedStores[] = [
            'store_name' => strtoupper($store['store_name']),
            'total_sales' => floatval($store['total_sales']),
            'total_orders' => intval($store['total_orders'])
        ];
    }
    
    $response = [
        'success' => true,
        'stores' => $formattedStores,
        'forecasts' => $forecasts,
        'date' => $today,
        'timestamp' => date('c')
    ];
    
    echo json_encode($response);
    
} catch (Exception $e) {
    http_response_code(500);
    echo json_encode([
        'success' => false,
        'error' => $e->getMessage(),
        'timestamp' => date('c')
    ]);
}
?>