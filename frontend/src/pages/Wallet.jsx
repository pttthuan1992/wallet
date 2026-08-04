import { Card, Typography } from 'antd';

function Wallet() {
  return (
    <Card title="Wallet" style={{ maxWidth: 960, margin: '0 auto', borderRadius: 20 }}>
      <Typography.Paragraph>
        This page is reserved for wallet details. You can add account cards, balance summaries, and transaction history here later.
      </Typography.Paragraph>
    </Card>
  );
}

export default Wallet;
