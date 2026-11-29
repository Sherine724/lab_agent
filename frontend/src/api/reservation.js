import request from '@/utils/request'

/*学生端：分页查询可预约的实验室列表*/
export function getBookableLabPageApi(params) {
  return request({
    url: '/api/reservation/lab/page',
    method: 'get',
    params: {
      page: params.page,
      page_size: params.pageSize,
      keywords: params.keywords
    }
  })
}

/*学生端：实验室详情（含该实验室下的设备列表）*/
export function getLabDetailApi(labId) {
  return request({
    url: `/api/reservation/lab/${labId}`,
    method: 'get'
  })
}

/*学生端：创建预约（实验室或设备）*/
export function createReservationApi(data) {
  return request({
    url: '/api/reservation',
    method: 'post',
    data
  })
}

/*学生端：我的预约分页列表*/
export function getMyReservationPageApi(params) {
  return request({
    url: '/api/reservation/my',
    method: 'get',
    params: {
      page: params.page,
      page_size: params.pageSize,
      status: params.status
    }
  })
}

/*学生端：取消预约*/
export function cancelReservationApi(reservationId) {
  return request({
    url: `/api/reservation/${reservationId}/cancel`,
    method: 'put'
  })
}

/*学生端：修改预约（修改后重新进入待审核）*/
export function updateReservationApi(reservationId, data) {
  return request({
    url: `/api/reservation/${reservationId}`,
    method: 'put',
    data
  })
}

/*学生端：删除预约记录*/
export function deleteReservationApi(reservationId) {
  return request({
    url: `/api/reservation/${reservationId}`,
    method: 'delete'
  })
}

/*管理端：预约审核分页列表*/
export function getAdminReservationPageApi(params) {
  return request({
    url: '/api/reservation/admin/page',
    method: 'get',
    params: {
      page: params.page,
      page_size: params.pageSize,
      status: params.status,
      target_type: params.targetType
    }
  })
}

/*管理端：审核预约（通过/驳回）*/
export function reviewReservationApi(reservationId, data) {
  return request({
    url: `/api/reservation/admin/${reservationId}/review`,
    method: 'put',
    data
  })
}
