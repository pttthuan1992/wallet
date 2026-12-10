export const moneyInputProps = {
  formatter(value) {
    const [whole, ...fraction] = String(value ?? '').replace(/,/g, '').split('.');
    return [whole.replace(/\B(?=(\d{3})+(?!\d))/g, ','), ...fraction].join('.');
  },
  parser: (value) => String(value ?? '').replace(/,/g, '')
};
