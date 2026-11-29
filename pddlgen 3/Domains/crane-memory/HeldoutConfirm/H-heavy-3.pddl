(define (problem ch3)
  (:domain crane-memory)
  (:objects
    c1 - crane
    t1 t2 - table
    h a b - block
  )
  (:init
    (handempty c1)
    (heavy-capable c1)
    (heavy h)
    (ontable h t1)
    (clear h)
    (ontable a t2)
    (ontable b t2)
    (clear a)
    (clear b)
  )
  (:goal (and
    (on h a)
    (on b h)
  ))
)
