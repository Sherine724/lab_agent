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
