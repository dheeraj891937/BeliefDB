(define (problem df3)
  (:domain crane-memory)
  (:objects
    c1 - crane
    t1 t2 - table
    a b c - block
  )
  (:init
    (handempty c1)
    (flagged t2)
    (ontable a t2)
    (clear a)
    (ontable b t1)
    (ontable c t1)
    (clear b)
    (clear c)
  )
  (:goal (and
    (on b c)
  ))
)
