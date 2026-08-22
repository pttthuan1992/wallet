# Wallet Frontend

This is a React + Vite frontend for the Wallet app, using Ant Design for UI components.

## Setup

1. Open a terminal in `frontend/`
2. Install dependencies:

```bash
npm install
```

3. Run the frontend:

```bash
npm run dev
```

4. Run the backend:
```bash
uvicorn main:app --reload
```
The app expects the backend API to be available at `http://localhost:8000`.

## Pages

- `User Profile` — view and edit user profile data.
- `Transfer Money` — submit a wallet transfer request.

## Notes

- The frontend uses `axios` to call backend endpoints in `src/api/client.js`.
- Use the `frontend/src/components` folder for reusable UI components.
- Use the `frontend/src/pages` folder for page-level routes.
