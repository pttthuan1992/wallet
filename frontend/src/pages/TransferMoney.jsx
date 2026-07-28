import { Card, Typography } from 'antd';
import TransferForm from '../components/TransferForm';

function TransferMoney() {
  return (
    <Card title="Transfer Money" style={{ maxWidth: 720, margin: '0 auto' }}>
      <Typography.Paragraph>
        Send money securely to another account using the wallet transfer API.
      </Typography.Paragraph>
      <TransferForm />
    </Card>
  );
}

export default TransferMoney;
