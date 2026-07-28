import { useState } from 'react';
import { Button, Form, Input, InputNumber, message } from 'antd';
import { createTransfer } from '../api/client';

function TransferForm() {
  const [loading, setLoading] = useState(false);

  const handleFinish = async (values) => {
    setLoading(true);
    try {
      await createTransfer({
        from_wallet_id: values.fromWalletId,
        to_wallet_id: values.toWalletId,
        amount: values.amount,
      });
      message.success('Transfer request submitted successfully.');
    } catch (error) {
      message.error('Unable to submit transfer.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Form layout="vertical" onFinish={handleFinish} initialValues={{ amount: 0 }}>
      <Form.Item name="fromWalletId" label="From Wallet ID" rules={[{ required: true, message: 'Please enter source wallet ID' }]}> 
        <Input placeholder="Source wallet ID" type="number" />
      </Form.Item>
      <Form.Item name="toWalletId" label="To Wallet ID" rules={[{ required: true, message: 'Please enter destination wallet ID' }]}> 
        <Input placeholder="Destination wallet ID" type="number" />
      </Form.Item>
      <Form.Item name="amount" label="Amount" rules={[{ required: true, message: 'Please enter transfer amount' }]}> 
        <InputNumber min={1} style={{ width: '100%' }} prefix="$" />
      </Form.Item>
      <Form.Item>
        <Button type="primary" htmlType="submit" loading={loading}>
          Submit Transfer
        </Button>
      </Form.Item>
    </Form>
  );
}

export default TransferForm;
