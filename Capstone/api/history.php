<?php
// api/history.php - Calendar history data API endpoints

header('Content-Type: application/json');
header('Access-Control-Allow-Origin: *');
header('Access-Control-Allow-Methods: GET, POST, PUT');
header('Access-Control-Allow-Headers: Content-Type');

require_once 'config.php';

$db = new Database();
$conn = $db->getConnection();
$method = $_SERVER['REQUEST_METHOD'];

if ($method === 'GET') {
    handleGetHistory($conn);
} elseif ($method === 'POST') {
    handlePostHistory($conn);
} elseif ($method === 'PUT') {
    handlePutHistory($conn);
} else {
    http_response_code(405);
    echo json_encode(['error' => 'Method not allowed']);
}

function handleGetHistory($conn) {
    $date = $_GET['date'] ?? null;
    
    if ($date) {
        // Get history for a specific date
        $stmt = $conn->prepare("SELECT id, date, soil_moisture, soil_ph, soil_nutrients, watering_notes, weather_high, weather_low, weather_humidity FROM calendar_history WHERE date = ?");
        $stmt->bind_param("s", $date);
    } else {
        // Get all history records
        $stmt = $conn->prepare("SELECT id, date, soil_moisture, soil_ph, soil_nutrients, watering_notes, weather_high, weather_low, weather_humidity FROM calendar_history ORDER BY date");
    }
    
    $stmt->execute();
    $result = $stmt->get_result();
    $history = [];
    
    while ($row = $result->fetch_assoc()) {
        $history[] = $row;
    }
    
    http_response_code(200);
    echo json_encode(['success' => true, 'data' => $history]);
    $stmt->close();
}

function handlePostHistory($conn) {
    $input = json_decode(file_get_contents('php://input'), true);
    
    if (!isset($input['date'])) {
        http_response_code(400);
        echo json_encode(['error' => 'Missing required date field']);
        return;
    }
    
    $stmt = $conn->prepare("INSERT INTO calendar_history (date, soil_moisture, soil_ph, soil_nutrients, watering_notes, weather_high, weather_low, weather_humidity) VALUES (?, ?, ?, ?, ?, ?, ?, ?)");
    $stmt->bind_param(
        "sidssiii",
        $input['date'],
        $input['soil_moisture'] ?? null,
        $input['soil_ph'] ?? null,
        $input['soil_nutrients'] ?? null,
        $input['watering_notes'] ?? null,
        $input['weather_high'] ?? null,
        $input['weather_low'] ?? null,
        $input['weather_humidity'] ?? null
    );
    
    if ($stmt->execute()) {
        http_response_code(201);
        echo json_encode(['success' => true, 'id' => $stmt->insert_id]);
    } else {
        http_response_code(500);
        echo json_encode(['error' => 'Failed to create history record']);
    }
    
    $stmt->close();
}

function handlePutHistory($conn) {
    $input = json_decode(file_get_contents('php://input'), true);
    
    if (!isset($input['id'])) {
        http_response_code(400);
        echo json_encode(['error' => 'Missing required id field']);
        return;
    }
    
    $stmt = $conn->prepare("UPDATE calendar_history SET soil_moisture = ?, soil_ph = ?, soil_nutrients = ?, watering_notes = ?, weather_high = ?, weather_low = ?, weather_humidity = ? WHERE id = ?");
    $stmt->bind_param(
        "idssiii i",
        $input['soil_moisture'] ?? null,
        $input['soil_ph'] ?? null,
        $input['soil_nutrients'] ?? null,
        $input['watering_notes'] ?? null,
        $input['weather_high'] ?? null,
        $input['weather_low'] ?? null,
        $input['weather_humidity'] ?? null,
        $input['id']
    );
    
    if ($stmt->execute()) {
        http_response_code(200);
        echo json_encode(['success' => true]);
    } else {
        http_response_code(500);
        echo json_encode(['error' => 'Failed to update history record']);
    }
    
    $stmt->close();
}
?>
