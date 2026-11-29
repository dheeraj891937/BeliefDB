(define (problem p08)
  (:domain blocks-complex)
  (:objects
    c1 - crane
    t1 - table
    heavy1 light1 light2 - block
  )
  (:init
    (handempty c1)
    (heavy-capable c1)
    (heavy heavy1)
    (ontable heavy1 t1)
    (ontable light1 t1)
    (ontable light2 t1)
    (clear heavy1)
    (clear light1)
    (clear light2)
  )
  (:goal (and
    (on light2 light1)
    (on light1 heavy1)
  ))
)