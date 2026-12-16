export interface Notification {
  id: number;
  type: string;
  title: string;
  body: string;
  link: string | null;
  is_read: boolean;
  created_at: string;
}
export interface NotificationList { unread: number; items: Notification[] }
