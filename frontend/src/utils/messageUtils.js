export function GetErrorMessage(error, defaultMsg) {
  return error?.response?.data?.detail || error?.response?.data?.message || defaultMsg;
}
