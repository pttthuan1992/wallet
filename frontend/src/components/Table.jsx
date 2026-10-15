import { useState } from 'react';
import { Button, Card, Form, message, Modal, Popconfirm, Space, Table as AntTable, Typography } from 'antd';
import { GetErrorMessage } from '../utils/messageUtils';

function toggleSelection(selectedIds, setSelectedIds, id) {
  setSelectedIds(
    selectedIds.includes(id) ? selectedIds.filter((item) => item !== id) : [...selectedIds, id]
  );
}

/**
 * Card + selectable table + add/edit modal, shared by any entity tab
 * (Users, Wallets, ...). Entity-specific bits are passed in as props.
 */
function Table({ title, items, columns, renderFields, onAdd, onEdit, onDelete }) {
  const [form] = Form.useForm();
  const [editing, setEditing] = useState(null); // null = closed, {} = new, record = edit
  const [saving, setSaving] = useState(false);
  const [selectedIds, setSelectedIds] = useState([]);

  const openCreate = () => {
    form.resetFields();
    setEditing({});
  };
  const openEdit = () => {
    const record = items.find((item) => item.id === selectedIds[0]);
    form.setFieldsValue(record);
    setEditing(record);
  };

  const handleSubmit = async (values) => {
    setSaving(true);
    try {
      if (editing?.id) {
        await onEdit(editing, values);
      } else {
        await onAdd(values);
      }
      message.success('Saved successfully.');
      setEditing(null);
    } catch (error) {
      message.error(GetErrorMessage(error, 'Failed to save.'));
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async () => {
    try {
      await onDelete(selectedIds);
      message.success('Deleted successfully.');
      setSelectedIds([]);
    } catch (error) {
      message.error(GetErrorMessage(error, 'Failed to delete.'));
    }
  };

  return (
    <Card
      title={title}
      extra={
        <Space>
          <Button type="primary" onClick={openCreate}>Add</Button>
          <Button disabled={selectedIds.length !== 1} onClick={openEdit}>Edit</Button>
          <Popconfirm title="Delete selected row(s)?" onConfirm={handleDelete} disabled={selectedIds.length === 0}>
            <Button danger disabled={selectedIds.length === 0}>Delete</Button>
          </Popconfirm>
        </Space>
      }
      style={{ borderRadius: 20 }}
    >
      <div style={{ display: 'flex', justifyContent: 'flex-end', marginBottom: 8 }}>
        <Typography.Text type="secondary">{items.length.toLocaleString()} records</Typography.Text>
      </div>
      <AntTable
        rowKey="id"
        dataSource={items}
        rowSelection={{ selectedRowKeys: selectedIds, onChange: setSelectedIds }}
        onRow={(record) => ({
          onClick: () => toggleSelection(selectedIds, setSelectedIds, record.id),
          style: { cursor: 'pointer' }
        })}
        columns={columns}
      />
      <Modal
        title={editing?.id ? `Edit ${title}` : `Add ${title}`}
        open={!!editing}
        onCancel={() => setEditing(null)}
        onOk={() => form.submit()}
        confirmLoading={saving}
      >
        <Form form={form} layout="vertical" onFinish={handleSubmit}>
          {renderFields(editing)}
        </Form>
      </Modal>
    </Card>
  );
}

export default Table;
