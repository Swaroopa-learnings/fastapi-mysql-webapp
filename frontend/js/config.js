// Frontend configuration: the only file that changes between environments.
//
// Local development: the FastAPI backend runs on port 8000.
// In a cloud deployment, the deploy step replaces this file (or this value)
// with the real API address, e.g. "https://api.example.com/api/v1".
export const API_BASE_URL = "http://localhost:8000/api/v1";

// Prices are stored as plain numbers; this controls how they are displayed.
export const CURRENCY = "EUR";
export const LOCALE = "en-IE"; // en-IE formats euros as €1,234.50

// Products shown per page in the list.
export const PAGE_SIZE = 10;
