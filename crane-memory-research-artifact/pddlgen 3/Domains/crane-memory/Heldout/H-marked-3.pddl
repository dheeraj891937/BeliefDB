(define (problem hm3)
  (:domain crane-memory)
  (:objects
    c1 - crane
    t1 - table
    m a b - block
  )
  (:init
    (handempty c1)
    (ontable m t1)
    (ontable a t1)
    (ontable b t1)
    (clear m)
    (clear a)
    (clear b)
    (marked m)
  )
  (:goal (and
    (on a b)
    (on b m)
  ))
)
